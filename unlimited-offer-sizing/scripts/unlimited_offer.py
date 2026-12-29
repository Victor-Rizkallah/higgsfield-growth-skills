#!/usr/bin/env python3
"""Size an all-you-can-use offer against real usage. Standard library only (Python 3.8+).

Input: a CSV with one row per user per month under today's plans.

    user,month,units,allowance
    u001,2026-07,42,200
    u001,2026-08,55,200

  user        any identifier (no names or emails needed)
  month       YYYY-MM
  units       units used that month; write 0 for a subscribed month with no use
  allowance   optional. What today's plan allowed that month. With it the script can see
              how often usage is held down by the plan, which hides what people would use.
              Leave the cell blank where the plan had no limit.

    python unlimited_offer.py usage.csv --unit-cost 0.06 --price 15 --buyers 1500 \\
        --capacity 14000 --caps 500,1000,2000 --cap 1000

How buyers differ from today's users is assumed, not measured:
  --self-selection M   the heaviest user is M times as likely to buy as the lightest, in a
                       straight line by usage rank in between
  --usage-growth G     each buyer uses G times what they use today once use costs nothing

With no --cap the verdict can be "pays" only if nobody in the file, in their heaviest month,
would cost more than they pay. Otherwise the script asks for a cap as a number.

Units that pile up (gigabytes kept, seats, saved items) are not a monthly flow. For those add --stored: units is then
the total held at the end of the month, --unit-cost is the cost of holding one unit for a month, only the latest month
is read, and the limit is worded as a total.

Three figures for heavy use are kept apart: a buyer's average month (the table), the heaviest single month observed in
the file, and that month raised by the growth assumption (the one the no-cap test uses).

Rates are fractions (0.05) or carry a percent sign (5%). A bare 5 is refused, and so is a bare 1.
Numbers use a full stop for decimals and no thousands separators.
"""
import argparse
import bisect
import csv
import io
import math
import random
import re
import sys

VERDICTS = {
    "pays": "the offer pays with the stated limits",
    "nocap": "the offer pays with no cap",
    "setcap": "no cap stated: set one before you sell it",
    "fixed": "no allowance can pay at this price: raise it or cut the fixed cost",
    "sinks": "the heaviest users sink it: cap or reprice",
    "capacity": "capacity cannot serve it: do not launch",
    "binds": "the cap binds for too many buyers: do not call it unlimited",
    "small": "too small to read",
    "close": "too close to call",
}
# Verdicts that say the same thing about the money, so moving between them is not a change of answer.
SAME = {"nocap": "setcap", "fixed": "binds"}
MIN_USERS = 200            # below this a one-in-a-hundred heavy user may not appear at all (our rule of thumb)
MAX_VALUE = 1e12           # larger numbers are typing errors
RESAMPLES = 1000
SEED = 20261229
PICKS = {}
DAYS = 30.4                # days in an average month
CEILING_SHARE = 0.20       # above this share of user-months at the allowance, usage is too censored to trust


LOOSE = 2.0                # a cap above this many times the heaviest month limits nobody (our rule of thumb)
SENS = 0.25                # sensitivity tables move each input 25% down and up
CLOSE_FLIP = 0.10          # a verdict that flips when one input moves 10% is not reported as settled
NUMBER = re.compile(r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$")


def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def _plain_error(self, message):
    # argparse would print a usage block; one sentence is enough.
    msg = str(message).strip()
    msg = msg[:1].upper() + msg[1:]
    fail(msg.rstrip(".") + ". Run with --help to see the options.")


argparse.ArgumentParser.error = _plain_error


def parse_number(text, name, minimum=0.0):
    s = str(text).strip()
    if s == "":
        fail(f"{name} is blank; a number is needed.")
    if "," in s:
        fail(f"{name} is '{s}'. Use a full stop for decimals and no thousands separators (1.5, 12000).")
    if s.lower().lstrip("+-") in ("nan", "inf", "infinity"):
        fail(f"{name} is '{s}'; it must be a finite number.")
    if not NUMBER.match(s):
        fail(f"{name} is '{s}', which is not a plain number.")
    x = float(s)
    if math.isinf(x):
        fail(f"{name} is '{s}'; it must be a finite number.")
    if abs(x) > MAX_VALUE:
        fail(f"{name} is '{s}', which is too large to be a real value; the most accepted is 1,000,000,000,000.")
    if x < 0:
        fail(f"{name} is {s}; it cannot be negative.")
    if x < minimum:
        fail(f"{name} is {s}; it must be at least {minimum:g}.")
    return x


def parse_positive(text, name):
    x = parse_number(text, name)
    if x == 0:
        fail(f"{name} is 0; it must be above zero.")
    return x


def parse_whole(text, name, minimum=0):
    x = parse_number(text, name, minimum)
    if x != int(x):
        fail(f"{name} is {str(text).strip()}; it must be a whole number.")
    return int(x)


def parse_rate(text, name):
    s = str(text).strip()
    is_pct = s.endswith("%")
    if is_pct and re.match(r"^-[0-9.]+%$", s):
        fail(f"{name} is {s}; it cannot be negative.")
    x = parse_number(s[:-1] if is_pct else s, name)
    if is_pct:
        x /= 100.0
        if x > 1:
            fail(f"{name} is {s}; it cannot exceed 100%.")
    elif x >= 1:
        fail(f"{name} is {s}, which is ambiguous. Give a rate as a fraction (0.35) or with a percent sign (35%, 100%).")
    return x


def check_currency(text):
    s = str(text).strip()
    if s and not re.match(r"^[A-Za-z]{2,5}$", s):
        fail(f"--currency is '{s}'; give a letter code such as EUR.")
    return s.upper()


def load_csv(path, required, optional):
    """Return ([(line number, row dict), ...], names of columns not used)."""
    need = ", ".join(required)
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            raw = f.read()
    except FileNotFoundError:
        fail(f"File not found: {path}.")
    except IsADirectoryError:
        fail(f"{path} is a folder, not a CSV file.")
    except UnicodeDecodeError:
        fail(f"{path} is not UTF-8 text. Save it as a UTF-8 CSV.")
    except OSError as e:
        fail(f"Cannot read {path}: {e.strerror or e}.")
    if not raw.strip():
        fail(f"{path} is empty. Expected a header row with: {need}.")
    if "\x00" in raw:
        fail(f"{path} contains null bytes, so it is not a plain text CSV. Save it as a UTF-8 CSV.")
    try:
        reader = csv.reader(io.StringIO(raw), strict=True)
        rows = [(reader.line_num, r) for r in reader]
    except csv.Error as e:
        fail(f"{path} is not a readable CSV: {e}.")
    rows = [(n, r) for n, r in rows if any(c.strip() for c in r)]
    if not rows:
        fail(f"{path} holds only commas and blanks. Expected a header row with: {need}.")
    header = [h.strip().lower() for h in rows[0][1]]
    if len(header) == 1 and ";" in header[0]:
        fail(f"{path} looks semicolon-delimited. Save it as a comma-separated CSV with full stops for decimals.")
    if len(header) == 1 and "\t" in header[0]:
        fail(f"{path} looks tab-delimited. Save it as a comma-separated CSV.")
    seen = set()
    for h in header:
        if h in seen:
            fail(f"Column '{h}' appears twice in the header of {path}.")
        seen.add(h)
    for c in required:
        if c not in header:
            fail(f"{path} has no column '{c}'. Found: {', '.join(header)}.")
    out = []
    for n, r in rows[1:]:
        if len(r) != len(header):
            hint = " A decimal comma such as 1,5 splits one value into two cells." if len(r) > len(header) else ""
            fail(f"Row {n} of {path} has {len(r)} cells; the header has {len(header)}.{hint}")
        out.append((n, {h: c.strip() for h, c in zip(header, r)}))
    if not out:
        fail(f"{path} has a header but no data rows.")
    return out, [h for h in header if h not in required and h not in optional]


def money(x, cur):
    a = abs(x)
    body = f"{a:,.2f}" if a < 1000 else f"{a:,.0f}"
    sign = "-" if x < 0 and body.strip("0.,") else ""
    return f"{sign}{cur + ' ' if cur else ''}{body}"


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def join_labels(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


class Offer:
    """The inputs of one scenario. copy(**changes) gives a changed scenario."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def copy(self, **kw):
        d = dict(self.__dict__)
        d.update(kw)
        return Offer(**d)


def read_usage(path, stored=False):
    rows, ignored = load_csv(path, ["user", "month", "units"], ["allowance"])
    users, seen, months = {}, set(), set()
    held, limits = [], []
    for n, r in rows:
        u, m = r["user"], r["month"]
        if not u:
            fail(f"Row {n}: user is blank.")
        if not re.match(r"^[0-9]{4}-(0[1-9]|1[0-2])$", m):
            fail(f"Row {n}: month is '{m}'; write months as YYYY-MM, for example 2026-07.")
        if (u, m) in seen:
            fail(f"Row {n}: user '{u}' already has a row for {m}. One row per user per month.")
        seen.add((u, m))
        months.add(m)
        x = parse_number(r["units"], f"Row {n} units")
        held.append((u, m, x))
        if r.get("allowance", "") != "":
            a = parse_positive(r["allowance"], f"Row {n} allowance")
            limits.append((m, x >= 0.95 * a))
    if stored:
        # a total carries over from month to month, so only the latest one counts
        months = {max(months)}
    for u, m, x in held:
        if m in months:
            users.setdefault(u, []).append(x)
    with_allowance = sum(1 for m, _ in limits if m in months)
    at_ceiling = sum(1 for m, full in limits if full and m in months)
    if not any(x > 0 for xs in users.values() for x in xs):
        fail("Every units value is 0, so there is no usage to size an offer on.")
    return users, sorted(months), at_ceiling, with_allowance, ignored


def ranks(users):
    """Usage rank of each user from 0 (lightest) to 1 (heaviest); ties share the middle rank."""
    means = {u: sum(xs) / len(xs) for u, xs in users.items()}
    order = sorted(means, key=lambda u: (means[u], u))
    n, out, i = len(order), {}, 0
    while i < n:
        j = i
        while j + 1 < n and means[order[j + 1]] == means[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = ((i + j) / 2) / (n - 1) if n > 1 else 0.5
        i = j + 1
    return out


def per_buyer(o, cap):
    """For each user: (weight, mean units served, share of months over the cap, over it at least once)."""
    out = []
    for u, xs in o.users.items():
        w = 1 + (o.selection - 1) * o.rank[u]
        q = [x * o.growth for x in xs]
        if cap is None:
            out.append((w, sum(q) / len(q), 0.0, 0.0))
        else:
            over = sum(1 for x in q if x > cap * (1 + 1e-12))
            out.append((w, sum(min(x, cap) for x in q) / len(q), over / len(q), 1.0 if over else 0.0))
    return out


def usage_table(users, rank):
    """Running totals over user-months sorted by units, so any cap can be read without a new pass.

    Each user-month counts 1 / (that user's months), and the same times the user's rank.
    """
    rows = sorted((x, 1 / len(xs), rank[u] / len(xs), u) for u, xs in users.items() for x in xs)
    keys, sums = [], [(0.0, 0.0, 0.0, 0.0)]
    for x, one, by_rank, _ in rows:
        a, b, c, d = sums[-1]
        keys.append(x)
        sums.append((a + one, b + one * x, c + by_rank, d + by_rank * x))
    return keys, sums


def read_cap(o, cap):
    """(average units served per buyer, share of buyers over the cap in an average month)."""
    keys, sums = o.table
    end = sums[-1]
    cut = float("inf") if cap is None else cap / o.growth * (1 + 1e-12)
    at = sums[bisect.bisect_right(keys, cut)]
    s = o.selection - 1
    over = (end[0] - at[0]) + s * (end[2] - at[2])
    under = at[1] + s * at[3]
    total = end[0] + s * end[2]
    return (under * o.growth + (over * cap if cap is not None else 0.0)) / total, over / total


def units_at(o, cap):
    return read_cap(o, cap)[0]


def margin_at(o, cap):
    return o.price - o.other - o.unit_cost * units_at(o, cap)


def breakeven_cap(o):
    """Highest cap at which the average buyer still leaves the target margin. None if no cap does."""
    goal = o.price * o.target
    if o.price - o.other < goal:
        return None
    top = max(x for xs in o.users.values() for x in xs) * o.growth
    if margin_at(o, top) >= goal:
        return top
    lo, hi = 0.0, top
    for _ in range(45):
        mid = (lo + hi) / 2
        if margin_at(o, mid) >= goal:
            lo = mid
        else:
            hi = mid
    return floor_sig(lo) if lo > 0 else None


def ceil_sig(x):
    """Round up to three significant figures."""
    if x <= 0:
        return 0.0
    step = 10.0 ** (math.floor(math.log10(x)) - 2)
    return math.ceil(x / step - 1e-9) * step


def floor_sig(x):
    """Round down to three significant figures, so the printed cap is never above the true one."""
    if x <= 0:
        return 0.0
    step = 10.0 ** (math.floor(math.log10(x)) - 2)
    return math.floor(x / step + 1e-9) * step


def hits_once(o, cap):
    """Share of buyers over the cap in at least one month of the file."""
    b = per_buyer(o, cap)
    return sum(w * once for w, _, _, once in b) / sum(w for w, _, _, _ in b)


def wilson(share, n, z=1.959964):
    den = 1 + z * z / n
    c = (share + z * z / (2 * n)) / den
    h = z * math.sqrt(share * (1 - share) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def evaluate(o):
    """Base reading of the offer as stated (with its cap, if it has one)."""
    b = per_buyer(o, o.cap)
    t = sum(w for w, _, _, _ in b)
    r = {"b": b, "t": t}
    r["units"] = sum(w * q for w, q, _, _ in b) / t
    r["cost"] = o.other + o.unit_cost * r["units"]
    r["margin"] = o.price - r["cost"]
    r["loss_share"] = sum(w for w, q, _, _ in b if o.other + o.unit_cost * q > o.price) / t
    r["hit"] = read_cap(o, o.cap)[1] if o.cap is not None else 0.0
    r["peak"] = o.buyers * r["units"] / DAYS * o.peak if o.buyers is not None else None
    r["be_cap"] = breakeven_cap(o)
    r["be_hit"] = read_cap(o, r["be_cap"])[1] if r["be_cap"] is not None else 1.0
    # The no-cap test: the heaviest month of the heaviest user, with use raised by the growth assumption,
    # still leaves the target. Then self-selection cannot hurt, even if only that user bought.
    r["worst"] = o.other + o.unit_cost * top_use(o)
    found = []
    if o.price - o.other <= o.price * o.target:
        found.append("fixed")          # the fixed cost alone uses up the price, so no allowance helps
    if r["peak"] is not None and o.capacity is not None and r["peak"] > o.capacity:
        found.append("capacity")
    if o.cap is not None and r["hit"] > o.max_hit:
        found.append("binds")
    if r["margin"] < o.price * o.target and "fixed" not in found:
        # A cap rescues the offer honestly only if few buyers would meet it.
        k = "sinks" if r["be_hit"] <= o.max_hit else "binds"
        if k not in found:
            found.append(k)
    if o.cap is None and not [k for k in found if k != "capacity"]:
        if r["worst"] > o.price * (1 - o.target) + 1e-9:
            found.append("setcap")
        elif not found:
            found.append("nocap")
    r["found"] = found or ["pays"]
    r["key"] = r["found"][0]
    return r


def top_use(o):
    """The heaviest single month in the file, raised by the growth assumption."""
    return max(x for xs in o.users.values() for x in xs) * o.growth


def heaviest(o):
    """Name and size of the heaviest use in the file: what was observed, then what the no-cap test uses."""
    name = "the largest total stored by anyone in the file" if o.stored else "the heaviest single month in the file"
    return name, f"{num(top_use(o) / o.growth)} {o.unit} observed, {num(top_use(o))} with assumed growth"


def effective_n(o):
    ws = [w for w, _, _, _ in per_buyer(o, None)]
    return sum(ws) ** 2 / sum(w * w for w in ws)


KNOBS = [("price", "price"), ("cost per unit", "unit_cost"), ("usage growth", "growth"),
         ("self-selection", "selection"), ("number of buyers", "buyers"), ("peak factor", "peak")]
FLOORS = {"growth": 1.0, "selection": 1.0, "peak": 1.0}


def knobs_of(o):
    return KNOBS if o.buyers is not None else KNOBS[:4]


def moved(o, attr, f):
    return o.copy(**{attr: max(FLOORS.get(attr, 0.0), getattr(o, attr) * f)})


def beyond_use(o, cap):
    """True if nobody in the file would reach this cap even with use 10% higher."""
    return cap >= top_use(o) * (1 + CLOSE_FLIP)


def limits_nothing(o, cap):
    """True if a cap is so far above any use in the file, and so costly if used up, that it protects nobody."""
    return cap > top_use(o) * LOOSE * (1 + 1e-9) and o.other + o.unit_cost * cap > o.price * (1 - o.target) + 1e-9


def decide(o, ceiling):
    """The verdict as printed: (key, [(reason, what settles it)], base reading, margin interval)."""
    r = evaluate(o)
    lo, hi = bootstrap_margin(o, o.cap)
    if r["key"] == "fixed":
        return "fixed", [], r, lo, hi
    near = [(lab, evaluate(moved(o, at, f))["key"]) for lab, at in knobs_of(o)
            for f in (1 - CLOSE_FLIP, 1 + CLOSE_FLIP)]
    base = SAME.get(r["key"], r["key"])
    flips = []
    for lab, k in near:
        if SAME.get(k, k) != base and lab not in flips:
            flips.append(lab)
    reasons = []
    if flips:
        guess = [x for x in flips if x != "price"]
        reasons.append((f"a 10% move in {join_labels(flips)} changes it",
                        "measure " + join_labels(guess) if guess else "leave more room in the price"))
    if r["key"] in ("pays", "nocap", "setcap", "sinks") and lo < o.price * o.target <= hi:
        reasons.append(("the 95% interval of the margin per buyer spans the target", "bring usage for more users"))
    if r["key"] in ("pays", "binds") and o.cap is not None and not beyond_use(o, o.cap):
        h1, h2 = wilson(r["hit"], effective_n(o))
        if h1 <= o.max_hit < h2:
            reasons.append((f"the share of buyers the cap stops cannot be told apart from the {pct(o.max_hit)} line",
                            "bring usage for more users, or state a higher cap"))
    if r["key"] in ("pays", "nocap", "setcap") and ceiling is not None and ceiling > CEILING_SHARE:
        reasons.append((f"{pct(ceiling)} of user-months sit at today's allowance, so real demand is hidden",
                        "sell a small paid test with the allowance lifted"))
    if reasons:
        return "close", reasons, r, lo, hi
    if r["key"] == "nocap" and any(k == "setcap" for _, k in near):
        return "setcap", [], r, lo, hi     # "no cap" has to survive a 10% move, or a cap is needed
    return r["key"], [], r, lo, hi


def worse_cases(o):
    """The offer as given and with each input 10% worse (self-selection both ways)."""
    out = [o, moved(o, "price", 1 - CLOSE_FLIP), moved(o, "selection", 1 - CLOSE_FLIP)]
    return out + [moved(o, at, 1 + CLOSE_FLIP) for _, at in knobs_of(o) if at != "price"]



def room_for(o, cap):
    """Buyers that fit with 10% spare on the busiest day, under this cap. None if capacity is not given."""
    units = units_at(o, cap)
    if o.capacity is None or units <= 0:
        return None
    return math.floor(o.capacity * DAYS / (o.peak * units) / (1 + CLOSE_FLIP) - 1e-6)


def serving_cap(o, top, buyers):
    """Highest cap, up to top, at which this many buyers fit with 10% spare on the busiest day. 0 if none does."""
    def fits(cap):
        room = room_for(o, cap)
        return room is None or room >= buyers
    if fits(top):
        return top
    lo, hi = 0.0, top
    for _ in range(45):
        mid = (lo + hi) / 2
        if fits(mid):
            lo = mid
        else:
            hi = mid
    return floor_sig(lo)


def settling_caps(o):
    """(lowest, highest) cap that would read "pays" at this price, 10% rule and intervals included.

    Capacity is left out here; print_settling narrows the range to what it can serve, or limits the buyers.
    lowest: few enough buyers meet it. highest: it still leaves the target; None if any cap does,
    0 if none does. The two are worked out apart, so lowest can be above highest.
    """
    cases, goal, n = worse_cases(o), o.price * o.target, effective_n(o)
    top = top_use(o) * (1 + CLOSE_FLIP)

    def money_ok(cap):
        for v in cases:
            u = units_at(v, cap)
            if v.price - v.other - v.unit_cost * u < v.price * v.target:
                return False
        return True

    def sure(cap):
        return money_ok(cap) and bootstrap_margin(o, cap)[0] >= goal

    def few(cap):
        if any(read_cap(v, cap)[1] > o.max_hit for v in cases):
            return False
        return beyond_use(o, cap) or wilson(read_cap(o, cap)[1], n)[1] <= o.max_hit

    def search(ok, steps, low, high, rising):
        for _ in range(steps):
            mid = (low + high) / 2
            if ok(mid) == rising:
                high = mid
            else:
                low = mid
        return high if rising else low

    lowest = ceil_sig(search(few, 24, 0.0, top, True))
    if sure(None):
        highest = None
    else:
        highest = floor_sig(search(money_ok, 24, 0.0, top, False))
        if highest > 0 and not sure(highest):
            highest = floor_sig(search(sure, 12, 0.0, highest, False))
    return lowest, highest


def settling_price(o, cap):
    """Lowest price that would read "pays" with this cap."""
    cases = worse_cases(o)
    need = [o.price - bootstrap_margin(o, cap)[0]]
    for v in cases:
        need.append((v.other + v.unit_cost * units_at(v, cap)) * (o.price / v.price))
    price = math.ceil(max(need) / (1 - o.target) * 100 + 1e-6) / 100
    return price if price < 1000 else float(math.ceil(price))      # money() prints no cents from 1,000 up


def bootstrap_margin(o, cap):
    """95% percentile interval for the average margin per buyer, resampling users."""
    b = per_buyer(o, cap)
    weight, used = [w for w, _, _, _ in b], [w * q for w, q, _, _ in b]
    n = len(b)
    if n not in PICKS:                 # the same resamples serve every cap and price that is tried
        rng = random.Random(SEED)
        PICKS[n] = [rng.choices(range(n), k=n) for _ in range(RESAMPLES)]
    out = [o.price - o.other - o.unit_cost * sum(map(used.__getitem__, pick)) / sum(map(weight.__getitem__, pick))
           for pick in PICKS[n]]
    out.sort()
    return out[int(0.025 * RESAMPLES)], out[int(0.975 * RESAMPLES) - 1]


def quantile(pairs, q):
    """Weighted quantile of (value, weight) pairs."""
    pairs = sorted(pairs)
    goal, run_ = q * sum(w for _, w in pairs), 0.0
    for v, w in pairs:
        run_ += w
        if run_ >= goal - 1e-12:
            return v
    return pairs[-1][0]


def num(x):
    if x >= 100 or x == int(x):
        return f"{x:,.0f}"
    return f"{x:.3g}"


SHORT = re.compile(r"^(?:for )?(?:the )?(?:first |next )?([0-9]+|an?|one|two|three|four|five|six|seven|eight|nine|ten)[ -]*"
                   r"(hour|day|week)s?\b(?! (?:a|an|per|every|each|to|or)\b)", re.I)
LONG = re.compile(r"^(?:for )?(?:the )?(?:first |next )?(?:[0-9]+|an?|one|two|three|four|five|six|seven|eight|nine|ten|twelve)?"
                  r"[ -]*(?:(?:calendar|full) )?(?:month|quarter|year)s?\b[^0-9]*$", re.I)
OPEN = re.compile(r"\b(subscri\w*|ongoing|(?:every|each|per|a) (?:month|year)|monthly|yearly|annual(?:ly)?|12 months)\b", re.I)
WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10}
PILES_UP = re.compile(r"\b(gb|tb|mb|gigabytes?|terabytes?|storage|stored|seats?|saved)\b", re.I)
NO_LIMIT = ("none", "no", "nothing", "no limit")
UNSAID = ("n/a", "na", "null", "unknown", "not sure", "not decided", "tbd", "todo", "?", "-")


def short_window(text):
    """(days, words) if the offer lasts less than 30 days, else None."""
    m = SHORT.match(text.strip())
    if not m:
        return None
    n = int(m.group(1)) if m.group(1).isdigit() else WORDS[m.group(1).lower()]
    unit = m.group(2).lower()
    days = n * {"hour": 1 / 24, "day": 1, "week": 7}[unit]
    return (days, plural(n, unit)) if 0 < days < 30 else None


def window_unread(text):
    """True if the words for how long the offer lasts are neither a length nor an open-ended or monthly term."""
    s = text.strip().rstrip(".")
    if not s or s.lower() in UNSAID + NO_LIMIT or SHORT.match(s):
        return False
    if LONG.match(s):
        return False
    return bool(re.search(r"[0-9]", s)) or not OPEN.search(s)


def cap_words(o, a, cap):
    """The cap as the customer reads it: (number, or None if it scales to nothing, words after the unit)."""
    if o.stored:
        return num(cap), "stored"
    short = short_window(a.window or "")
    if not short:
        return num(cap), "a month"
    scaled = math.floor(floor_sig(cap * short[0] / DAYS) + 1e-9)
    return (num(scaled) if scaled >= 1 else None), "in " + short[1]


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


WHO = {"person": "For use by one person", "team": "For use by one team, on its own work",
       "business": "For use by one business, on its own work"}
QUEUE = {"standard": "At busy times your jobs can take longer, because jobs bought one at a time or with credits go first",
         "same": "Your jobs run at the same speed as everyone else's"}


def limits_sentence(o, a, key, cap):
    """Return (headline, text, names of the limits nobody supplied)."""
    missing = []

    def given(value, label, wrap="{}", none=None):
        """The user's words, a visible marker if there are none, or `none` if they said there is no such limit."""
        s = (value or "").strip().rstrip(".").strip()
        if none is not None and s.lower() in NO_LIMIT:
            return none
        if not s or s.lower() in UNSAID or (none is None and s.lower() in NO_LIMIT):
            missing.append(label)
            s = f"[missing: {label}]"
        return wrap.format(s.replace("{", "(").replace("}", ")"))

    # the file holds one row per user, so a cap is per user even where a team or a business buys
    each = "person" if a.who == "person" else "user" if a.who else "buyer"
    covers = given(a.covers, "what is covered")
    window = given(a.window, "how long it lasts")
    size, per = cap_words(o, a, cap) if cap is not None else (None, "")
    if cap is not None and size is None:
        size = given("", f"a cap for {per[3:]}, as a number")
    if cap is not None:
        limit = f"up to {size} {a.unit} {per} per {each}"
    elif key == "nocap":
        limit = "with no monthly cap"
    else:
        limit = given("", "the monthly cap, as a number")
    parts = [f"Covers {covers} for {window}, {limit}"]
    if cap is not None:
        parts.append(given(a.over, "what happens at the cap", f"At {size.replace('{', '(')}, {{}}"))
    parts.append(given(a.quality, "any quality or size limit", "Quality limit: {}", ""))
    parts.append(given(a.at_once, "how many jobs can run at once", "Jobs at once: {}", ""))
    parts.append(QUEUE[a.queue] if a.queue else given("", "whether other jobs go first at busy times"))
    parts.append(WHO[a.who] if a.who else given("", "who may use it"))
    parts.append(given(a.not_allowed, "what is not allowed", "Not allowed: {}", ""))
    parts.append(given(a.flagged, "what happens to an account flagged for unusual use",
                       "If an account is flagged for unusual use, {}", ""))
    text = ". ".join(x[:1].upper() + x[1:] for x in parts if x) + "."
    if key in ("pays", "nocap"):
        head = f"Unlimited {a.unit}"
    elif key == "fixed":
        head = f"[missing: a price above the fixed cost per buyer] {a.unit}"
    elif cap is not None:
        head = f"Up to {size} {a.unit} {per}"
    else:
        head = f"[missing: a monthly cap] {a.unit}"
    return head, text, missing


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("usage", help="CSV of units used per user per month")
    p.add_argument("--unit-cost", required=True, help="what one more unit costs you")
    p.add_argument("--price", required=True, help="offer price per buyer per month, after payment fees and tax")
    p.add_argument("--other-cost", default="0", help="other monthly cost per buyer, such as support (default 0)")
    p.add_argument("--target-margin", default="0", help="share of the price to keep after costs (default 0: break even)")
    p.add_argument("--self-selection", default="3", help="heaviest user's likelihood to buy over the lightest's (default 3, assumed)")
    p.add_argument("--usage-growth", default="1.25", help="use under the offer over use today (default 1.25, assumed)")
    p.add_argument("--cap", help="the monthly fair-use cap written into the offer; leave out for no cap")
    p.add_argument("--caps", help="candidate caps to compare, for example 500,1000,2000")
    p.add_argument("--max-hit", default="5%", help="largest share of buyers a cap may stop in a month (default 5%%)")
    p.add_argument("--buyers", help="buyers expected at the busiest point of the offer")
    p.add_argument("--capacity", help="units a day you can serve to these buyers, after everyone else is served")
    p.add_argument("--peak-factor", default="2", help="busiest day over average day (default 2, assumed)")
    p.add_argument("--stored", action="store_true",
                   help="units pile up (storage, seats, saved items): read them as the total held at month end")
    p.add_argument("--unit", default="units", help="plural name of the unit, for the limits sentence")
    p.add_argument("--covers", help="what the offer covers, for the limits sentence")
    p.add_argument("--window", help="how long it lasts, for the limits sentence")
    p.add_argument("--queue", default="", choices=["standard", "same"],
                   help="standard (jobs bought singly or with credits go first) or same (no difference)")
    p.add_argument("--over", help="what happens at the cap, for example \"exports pause until next month\"")
    p.add_argument("--quality", help="quality or size limit, for the limits sentence, or none")
    p.add_argument("--at-once", help="how many jobs one buyer can run at once, a whole number, or none")
    p.add_argument("--who", default="", choices=["person", "team", "business"], help="who one purchase is for")
    p.add_argument("--not-allowed", help="uses you do not allow, for example \"resale\", or none")
    p.add_argument("--flagged",
                   help="what happens to an account flagged for unusual use, or none if you never act on one")
    p.add_argument("--currency", default="", help="code printed before money, for example EUR (default none)")
    a = p.parse_args()

    cur = check_currency(a.currency)
    for flag, v in (("--caps", a.caps), ("--covers", a.covers), ("--window", a.window), ("--over", a.over),
                    ("--quality", a.quality), ("--at-once", a.at_once), ("--not-allowed", a.not_allowed),
                    ("--flagged", a.flagged)):
        if v is not None and not v.strip():
            fail(f"{flag} is blank; give a value or leave the flag out.")
        if v is not None and re.search(r"[\x00-\x1f]", v):
            fail(f"{flag} holds a line break or a tab; write it as one line of plain text.")
    if a.at_once is not None and a.at_once.strip().lower() not in NO_LIMIT + UNSAID:
        a.at_once = str(parse_whole(a.at_once, "--at-once", 1))
    if not a.unit.strip():
        fail("--unit is blank; give the plural name of the unit, such as exports.")
    if re.search(r"[|\x00-\x1f]", a.unit):
        fail("--unit holds a | sign or a line break, which would break the tables; use plain text such as exports.")
    if a.stored and (a.buyers is not None or a.capacity is not None):
        fail("--stored cannot be used with --buyers and --capacity, which compare use per day; multiply the average "
             "total stored per buyer by the number of buyers instead.")
    if (a.buyers is None) != (a.capacity is None):
        fail("--buyers and --capacity go together: the peak check needs both.")
    caps = [parse_number(c, "--caps entry") for c in a.caps.split(",")] if a.caps else []
    if any(y <= x for x, y in zip(caps, caps[1:])):
        fail(f"--caps is '{a.caps.strip()}', which does not rise from each cap to the next; list the caps from low to high and "
             "leave out thousands separators (1500,2500 and not 1,500,2,500).")
    if caps and caps[0] == 0:
        fail("--caps entry is 0; it must be above zero.")
    target = parse_rate(a.target_margin, "--target-margin")
    if target >= 1:
        fail("--target-margin is 100%; no offer keeps the whole price once use costs something.")
    args = dict(
        unit_cost=parse_positive(a.unit_cost, "--unit-cost"), price=parse_positive(a.price, "--price"),
        other=parse_number(a.other_cost, "--other-cost"), target=target,
        selection=parse_number(a.self_selection, "--self-selection", 1),
        growth=parse_number(a.usage_growth, "--usage-growth", 1),
        cap=parse_positive(a.cap, "--cap") if a.cap is not None else None,
        max_hit=parse_rate(a.max_hit, "--max-hit"),
        buyers=parse_positive(a.buyers, "--buyers") if a.buyers is not None else None,
        capacity=parse_positive(a.capacity, "--capacity") if a.capacity is not None else None,
        peak=parse_number(a.peak_factor, "--peak-factor", 1))
    users, months, at_ceiling, with_allowance, ignored = read_usage(a.usage, a.stored)
    rank = ranks(users)
    o = Offer(users=users, rank=rank, table=usage_table(users, rank), unit=a.unit, stored=a.stored, **args)
    n = len(users)
    ignored_cap = o.cap if o.cap is not None and n >= MIN_USERS and limits_nothing(o, o.cap) else None
    if ignored_cap is not None:
        o = o.copy(cap=None)
    per_, when = ("stored", "at month end") if o.stored else ("a month", "in an average month")
    heavy, heavy_size = heaviest(o)
    rows = sum(len(xs) for xs in users.values())
    offer = f"{money(o.price, cur)} a month, " + (f"capped at {num(o.cap)} {a.unit} {per_}" if o.cap is not None else "no cap")

    print("# Unlimited offer sizing\n")
    if o.stored:
        print(f"Usage read: {n:,} users, by the total each held at the end of {months[-1]}. Earlier months are not used. "
              f"Offer: {offer}.")
    else:
        print(f"Usage read: {n:,} users, {rows:,} user-months, {months[0]} to {months[-1]}. Offer: {offer}.")
        if PILES_UP.search(a.unit):
            print(f"Do {a.unit} pile up from month to month? Then this reading is wrong: it treats them as new use each month, "
                  "and so does the limits sentence. Rerun with --stored.")
    if ignored_cap is not None:
        print(f"**The stated cap is read as no cap.** A cap of {num(ignored_cap)} is above anything a buyer could use, so it "
              f"limits nothing: {heavy} is {heavy_size}, and a buyer who used the whole cap would cost "
              f"{money(o.other + o.unit_cost * ignored_cap, cur)}. A cap counts here if it is no more than {LOOSE:g} times that second "
              "figure, or if the price covers a buyer who uses all of it.")
    if ignored:
        print(f"Columns not used: {', '.join(ignored)}.")
    print()

    if n < MIN_USERS:
        print(f"## Verdict: {VERDICTS['small']}\n")
        print(f"{n:,} users is below the {MIN_USERS} this needs. The answer rests on the few heaviest users, and in a "
              f"group this small a one-in-a-hundred user may not appear at all. Bring {MIN_USERS} or more users, "
              "ideally over three months.\n")
        if o.price - o.other <= o.price * o.target:
            print("One thing needs no more data: " + fixed_text(o, cur) + "\n")
        print_limits(o, a, "small", o.cap)
        return

    ceiling = at_ceiling / with_allowance if with_allowance else None
    key, reasons, r, lo, hi = decide(o, ceiling)
    goal = o.price * o.target
    neff = effective_n(o)
    hidden = ceiling is not None and ceiling > CEILING_SHARE
    low_cap = high_cap = None
    if key not in ("pays", "nocap", "fixed"):
        low_cap, high_cap = settling_caps(o)
    has_range = low_cap is not None and (high_cap is None or low_cap <= high_cap)
    # The allowance named in the text and used in the draft: the stated cap if it pays, else one that does.
    named = o.cap
    if key != "fixed" and r["margin"] < goal:
        named = high_cap or r["be_cap"]

    def per_buyer_cost(q):
        return o.other + o.unit_cost * q
    per = [(w, q, per_buyer_cost(q)) for w, q, _, _ in per_buyer(o, None)]
    un = sorted(per, key=lambda x: -x[1])
    total_u = sum(w * q for w, q, _ in un)

    def top_share(s):
        need, got, acc = s * sum(x[0] for x in un), 0.0, 0.0
        for w, q, _ in un:
            take = min(w, need - got)
            acc += take * q
            got += take
            if got >= need - 1e-12:
                break
        return acc / total_u

    serve = o.capacity * DAYS / (o.peak * r["units"]) if o.capacity is not None and r["units"] > 0 else None
    room = room_for(o, o.cap)
    unchecked = o.capacity is None
    print(f"## Verdict: {VERDICTS[key]}"
          + (" (capacity not checked)" if unchecked and key in ("pays", "nocap") else "") + "\n")
    if key == "close":
        print(f"The base case reads \"{VERDICTS[r['key']]}\", but " + "; and ".join(x for x, _ in reasons) + ".\n")
        print("To settle it: " + "; ".join(x for _, x in reasons) + ". Or change the offer to one of the figures under "
              "\"What would get a clear yes\".\n")
    explain = {
        "pays": f"The average buyer leaves {money(r['margin'], cur)} a month after costs"
                + f", and the cap stops {pct(r['hit'])} of buyers {when}.",
        "nocap": f"The average buyer leaves {money(r['margin'], cur)} a month after costs. The test for selling with no cap "
                 f"also holds: {heavy} ({heavy_size}) costs {money(r['worst'], cur)} a month against a price of {money(o.price, cur)}, so the offer would pay even if only "
                 "the heaviest user bought it. State it plainly as \"no monthly cap\". A script or a reseller could still "
                 "use more than anyone in this file.",
        "setcap": f"The average buyer leaves {money(r['margin'], cur)} a month after costs, but {heavy} "
                  f"({heavy_size}) would cost {money(r['worst'], cur)} against a price of {money(o.price, cur)}"
                  + (", which is too near to promise use with no cap. "
                     if r["worst"] <= o.price * (1 - o.target) + 1e-9 else
                     f", and the heaviest 5% of buyers use {pct(top_share(.05), 0)} of all {a.unit}. Light users pay for them. ")
                  + "Nothing in the offer limits that. A period or a queue does not either, so state the cap as a number.",
        "sinks": f"The average buyer leaves {money(r['margin'], cur)} a month against a target of {money(goal, cur)}. "
                 + (f"A cap of {num(r['be_cap'])} {a.unit} {per_} only just reaches the target, and stops "
                    f"{pct(r['be_hit'])} of buyers." if r["be_cap"] else ""),
        "capacity": f"The busiest day needs {num(r['peak'] or 0)} {a.unit} against {num(o.capacity or 0)} available. Sell to "
                    f"no more than {num(room or 0)} buyers, which leaves 10% spare on the busiest day, or wait until you "
                    "can serve more.",
        "binds": (f"The stated cap stops {pct(r['hit'])} of buyers {when}, over the {pct(o.max_hit)} line."
                  if o.cap is not None and r["hit"] > o.max_hit else
                  "No cap worth stating reaches the target margin at this price." if r["be_cap"] is None else
                  f"The offer loses its target margin, and the cap that would restore it ({num(r['be_cap'])} "
                  f"{a.unit}) would stop {pct(r['be_hit'])} of buyers, over the {pct(o.max_hit)} line.")
                 + (f" Sell it as a named allowance of {num(named)} {a.unit} {per_}" if named else
                    " Sell it as a named allowance")
                 + (", which leaves room for a 10% error in any one input" if named and named != o.cap and
                    named != r["be_cap"] else "") + ", or change the price.",
        "fixed": fixed_text(o, cur),
    }
    if key != "close":
        print(explain[key] + "\n")
    more = [k for k in r["found"] if k != r["key"]]
    if more:
        print("Also found: " + "; ".join(explain[k].rstrip(".") for k in more) + ".\n")
    if unchecked:
        print(f"**Capacity was not checked.** The average buyer would hold {num(r['units'])} {a.unit}. Multiply that by the "
              "number of buyers and compare it with the space you have before any launch decision.\n" if o.stored else
              "**Capacity was not checked.** Pass --buyers and --capacity before any launch decision.\n")

    print("## What buyers would cost\n")
    print("Buyers are today's users reweighted by the self-selection assumption, with use raised by the growth "
          "assumption. " + ("Each figure is the total a buyer holds.\n" if o.stored else
          "The buyer rows show each buyer's average month over the file. The last row is one single month, so it can "
          "be higher.\n"))

    print(f"| Buyer | {a.unit[:1].upper() + a.unit[1:]} {'stored' if o.stored else 'in their average month'}, uncapped | Cost a month |")
    print("|---|---|---|")
    for lab, q in (("Median", .5), ("Heaviest 10% start at", .9), ("Heaviest 5% start at", .95),
                   ("Heaviest 1% start at", .99), ("Heaviest buyer", 1.0)):
        v = quantile([(x[1], x[0]) for x in per], q)
        print(f"| {lab} | {num(v)} | {money(o.other + o.unit_cost * v, cur)} |")
    if not o.stored:
        print(f"| Heaviest single month in the file ({heavy_size}) | {num(top_use(o))} | {money(r['worst'], cur)} |")
    print()
    print(f"- The heaviest 1% of buyers use {pct(top_share(.01), 0)} of all uncapped {a.unit}; the heaviest 5% use "
          f"{pct(top_share(.05), 0)}.")
    t = r["t"]
    print(f"- Buyers who would cost more than they pay: {pct(r['loss_share'])} under the offer as stated"
          + (f", {pct(sum(w for w, _, c in per if c > o.price) / t)} with no cap." if o.cap is not None else "."))
    print(f"- Average margin per buyer a month: {money(r['margin'], cur)} (95% interval {money(lo, cur)} to "
          f"{money(hi, cur)}, {RESAMPLES:,} resamples of users, fixed seed).")
    if o.cap is not None:
        print(f"- Without the cap the average margin would be {money(margin_at(o, None), cur)}.")
        print(f"- A buyer who uses the whole cap costs {money(per_buyer_cost(o.cap), cur)} against a price of "
              f"{money(o.price, cur)}.")
        if o.cap >= top_use(o):
            print("- Nobody in the file would reach this cap, so it only limits use heavier than any seen here.")
    else:
        big = max(users, key=lambda u: (sum(users[u]) / len(users[u]), u))
        others = {u: xs for u, xs in users.items() if u != big}
        rest = o.copy(users=others, table=usage_table(others, rank))
        print(f"- Without the single heaviest user the average margin would be {money(margin_at(rest, None), cur)}.")
    if ceiling is not None:
        print(f"- {pct(ceiling)} of user-months with a stated allowance sit at 95% of it or more"
              + (". Those users may want more than the file shows." if at_ceiling else "."))
    else:
        print("- No allowance column: if today's plans have limits, real demand may be higher than the file shows.")
    print()

    print("## Where it breaks even\n")
    be = r["be_cap"]
    aim = "breaks even" if o.target == 0 else f"keeps {pct(o.target)} of the price"
    if be is None:
        print(f"- **Cap:** no cap {aim} at {money(o.price, cur)}." + (" The fixed cost comes first." if key == "fixed" else ""))
    elif be >= top_use(o):
        print(f"- **Cap:** the average buyer {aim} with no cap."
              + ("" if r["worst"] <= o.price * (1 - o.target) + 1e-9 else " The heaviest do not, so a cap is still needed."))
    else:
        h1, h2 = wilson(r["be_hit"], neff)
        print(f"- **Cap:** at {num(be)} {a.unit} {per_} per buyer or lower, the offer {aim}. That cap would stop "
              f"{pct(r['be_hit'])} of buyers {when} (95% interval {pct(h1)} to {pct(h2)}).")
    full = o.price - margin_at(o, None)
    print(f"- **Price:** with no cap, {money(math.ceil(full / (1 - o.target) * 100 - 1e-6) / 100, cur)} a month. A higher price also "
          "puts off light users first, so treat this as the lowest it could be.")
    print()
    if key == "fixed":
        print(f"The price has to be above {money(o.other / (1 - o.target), cur)} before any use is counted.\n")
    elif key not in ("pays", "nocap"):
        print_settling(o, a, cur, ceiling, hidden, low_cap, high_cap, has_range)

    if o.cap is not None and o.cap not in caps:
        caps.append(o.cap)
    if caps:
        print("## Candidate caps\n")
        print(f"| Cap{'' if o.stored else ' a month'} | Buyers stopped {when} | Stopped at least once in "
              f"{len(months)} month{'s' if len(months) != 1 else ''} | Average margin per buyer | Fair to call unlimited? |")
        print("|---|---|---|---|---|")
        for c in sorted(set(caps)):
            h, once = read_cap(o, c)[1], hits_once(o, c)
            c1, c2 = wilson(h, neff)
            ok = "no" if h > o.max_hit else ("unclear" if c2 > o.max_hit else "yes, with the limit beside the word")
            if limits_nothing(o, c):
                ok = "no, it limits nothing"
            print(f"| {num(c)} | {pct(h)} ({pct(c1)} to {pct(c2)}) | {pct(once)} | {money(margin_at(o, c), cur)} | {ok} |")
        print(f"\n\"No\" means more than {pct(o.max_hit)} of buyers would be stopped, or that the cap is too high to limit anyone. The brackets are 95% intervals.\n")

    if o.capacity is not None:
        print("## Peak demand against capacity\n")

        print(f"- Average day: {num(o.buyers * r['units'] / DAYS)} {a.unit}. Busiest day at {o.peak:g} times the "
              f"average: {num(r['peak'])}, which is {pct(r['peak'] / o.capacity, 0)} of the {num(o.capacity)} a day "
              "available.")
        if serve:
            print(f"- That capacity serves about {num(math.floor(serve))} buyers with nothing spare. Stop selling at "
                  f"{num(room)}, which leaves 10%.\n")

    print("## What the answer depends on\n")
    print("| Input | Margin per buyer, 25% lower | Margin per buyer, 25% higher | Reading, lower / higher |")
    print("|---|---|---|---|")
    swings = []
    for lab, at in knobs_of(o):
        d, u_ = evaluate(moved(o, at, 1 - SENS)), evaluate(moved(o, at, 1 + SENS))
        swings.append((abs(d["margin"] - u_["margin"]), lab))
        print(f"| {lab} | {money(d['margin'], cur)} | {money(u_['margin'], cur)} | {VERDICTS[d['key']]} / "
              f"{VERDICTS[u_['key']]} |")
    top = max(s for s, _ in swings)
    lead = [lab for s, lab in swings if abs(s - top) <= 1e-7 * max(top, 1e-9)]
    print(f"\nThe margin moves most with **{join_labels(lead)}**"
          + (", by the same amount" if len(lead) > 1 else "") + ". Self-selection and usage growth are assumptions "
          "until a small paid test measures them. They cannot go below 1.\n")

    print_limits(o, a, key, named)


def fixed_text(o, cur):
    left = "" if o.target == 0 else f", and you want to keep {pct(o.target)} of it"
    return (f"The other cost per buyer is {money(o.other, cur)} and the price is {money(o.price, cur)}{left}. That leaves "
            "nothing to pay for use, so no cap and no allowance can pay. Raise the price or cut that cost first.")


def print_settling(o, a, cur, ceiling, hidden, low_cap, high_cap, has_range):
    """The caps and the price that would read "pays", not only break even."""
    per_ = "stored" if o.stored else "a month"
    heavy, heavy_size = heaviest(o)
    print("## What would get a clear yes\n")
    if hidden:
        print("Nothing here does while today's limits hide what people would use. Run the paid test first.\n")
        return
    print(f"Break-even leaves no room for error. These figures still pay when any one input is 10% worse, so rerunning with "
          f"them gives \"{VERDICTS['pays']}\"{', as long as you also keep to any number of buyers named beside them' if o.buyers else ''}.\n")

    def fit(cap):
        """The offer with this cap, sold to no more buyers than fit, and the words for that."""
        room = room_for(o, cap)
        if room is None or room >= o.buyers or room < 1:
            return o.copy(cap=cap), ""
        return o.copy(cap=cap, buyers=float(room)), f" Capacity is the limit here: sell to no more than {num(room)} buyers."

    if decide(fit(o.cap)[0], ceiling)[0] in ("pays", "nocap"):
        print(f"- **Buyers:** no other change is needed with {num(room_for(o, o.cap))} buyers or fewer.\n")
        return
    loosest = high_cap                     # None: any cap pays, so stop at the heaviest month, or at the most that counts
    if loosest is None:
        loosest = ceil_sig(top_use(o)) if low_cap < top_use(o) else floor_sig(top_use(o) * LOOSE)
    if o.buyers is not None:
        loosest = min(loosest, serving_cap(o, loosest, min(o.buyers, 1.0)))
    served = loosest if o.buyers is None else serving_cap(o, loosest, o.buyers)
    short = served < loosest               # capacity, not money, stops the loosest cap for this many buyers
    top = served if served >= low_cap else loosest
    ok = low_cap <= top and all(decide(fit(c)[0], ceiling)[0] == "pays" for c in (low_cap, top))
    limit = ""
    if short and served >= low_cap:
        limit = f" Capacity sets the upper figure: with a looser cap it cannot serve {num(o.buyers)} buyers and keep 10% spare."
        if decide(fit(loosest)[0], ceiling)[0] == "pays":
            limit += f" A cap of {num(loosest)} would need {num(room_for(o, loosest))} buyers or fewer."
    elif short:
        limit = (f" Capacity is what blocks {num(o.buyers)} buyers, whichever of these caps you pick. Sell to no more than "
                 f"{num(room_for(o, top))} buyers, which holds across the range; at a cap of {num(low_cap)} the most is "
                 f"{num(room_for(o, low_cap))}.")
    at = money(o.price, cur)
    if ok:
        why = ""
        if high_cap is None and low_cap >= top_use(o):
            why = (" Nobody in the file would use that much. Any cap low enough to limit someone stops, or could stop, more "
                   f"than {pct(o.max_hit)} of buyers, so a named allowance is the plainer offer.")
        elif high_cap is None and top >= top_use(o):
            why = (f" {heavy[:1].upper() + heavy[1:]} is {heavy_size}. A cap above the second figure limits nobody seen here, "
                   f"and one above {LOOSE:g} times it is read as no cap unless the price covers a buyer who uses all of it.")
        print(f"- **Cap, at {at}:** from {num(low_cap)} to {num(top)} {a.unit} {per_}.{why}{limit}")
    elif o.buyers is not None and (room_for(o, low_cap) or 0) < 1:
        print(f"- **Cap, at {at}:** none. Capacity is what blocks: at {num(low_cap)} {a.unit}, the lowest cap few enough buyers "
              "would meet, it cannot serve even one buyer and keep 10% spare.")
    elif high_cap:
        print(f"- **Cap, at {at}:** none. A cap has to be {num(high_cap)} {a.unit} or lower to pay with room, and "
              f"{num(low_cap)} or higher to stop few enough buyers.")
    else:
        print(f"- **Cap, at {at}:** none. No cap pays with that much room.")
    # For the price route keep the stated cap if few enough buyers meet it, else the loosest useful one that can be served.
    loose = max(low_cap, ceil_sig(top_use(o)))
    if o.cap is not None:
        cap = max(o.cap, low_cap)
    elif o.buyers is not None:
        fits = serving_cap(o, loose, o.buyers)
        cap = fits if fits >= low_cap else loose
    else:
        cap = loose
    price = settling_price(o, cap)
    offer, limit = fit(cap)
    if price > o.price and decide(offer.copy(price=price), ceiling)[0] == "pays":
        print(f"- **Price, with a cap of {num(cap)}:** {money(price, cur)} a month or more."
              + (f" That cap is {heavy} ({heavy_size}), rounded up, so it stops nobody seen here. A lower cap needs less."
                 if cap == ceil_sig(top_use(o)) and cap > low_cap else "") + limit)
    elif price <= o.price and decide(offer, ceiling)[0] == "pays":
        print(f"- **Price:** no change needed with a cap of {num(cap)}.{limit}")
    print()


def print_limits(o, a, key, cap):
    head, text, missing = limits_sentence(o, a, key, cap)
    print("## The limits sentence\n")
    print("Put this next to the headline, in type people will read, not in a footnote or behind a link:\n")
    print(f"> **{head}.** {text}\n")
    size, per = cap_words(o, a, cap) if cap is not None else (None, "")
    if per.startswith("in "):
        print(f"The cap was sized at {num(cap)} {a.unit} a month. The sentence scales it to the {per[3:]} the offer lasts (over "
              f"{DAYS:g} days, rounded down). People use a short offer harder, so more of them may reach it than the shares "
              "above, which are for a month.\n")
    elif cap is not None and not o.stored and window_unread(a.window or ""):
        print("**Check the cap against the window.** The script cannot read --window as a number of days, so the cap is still per "
              "month and was not scaled. If the offer lasts less than a month, give --window as a single length such as "
              "\"7 days\", and the sentence scales the cap to it.\n")
    if a.who in ("team", "business"):
        print(f"This was sized per user, so the price and any cap are for each user, not for the whole {a.who}. If one purchase "
              f"covers everyone in the {a.who}, add their use into one row a month, rerun, and write \"per {a.who}\" "
              "yourself.\n")
    if key == "pays" and size is not None:
        print(f"Plainer, and safer if the cap is ever lowered: **Up to {size} {a.unit} {per}.**\n")
    if key == "binds":
        print("The headline states the number because the word \"unlimited\" would mislead too many buyers."
              + (f" Rerun with --cap {num(cap).replace(',', '')} before you sell it." if cap and cap != o.cap else "") + "\n")
    elif key not in ("pays", "nocap"):
        print("This is a draft. The verdict does not support the offer yet, so do not publish it as it stands.\n")
    if missing:
        print(f"**Do not publish this yet.** Not supplied: {'; '.join(missing)}. Decide each one, then rerun with the "
              "matching flag.\n")
    print("## What this does not show\n")
    print("- Who will really buy. Today's users stand in for buyers, and the offer may draw people unlike them, "
          "resellers and scripts included.")
    print("- Demand by the hour. A day can fit inside capacity while its busiest hour does not.")
    print("- Whether the offer raises sales, or moves people off plans that earn more.")
    print("- Whether the wording meets the law where you sell. Have it checked.")
    print(f"- Certainty at the minimum. {MIN_USERS} users is our rule of thumb for the fewest this can be read on.")
    if o.stored:
        print("- How fast stored units pile up. --usage-growth has to cover the whole time buyers keep adding, so rerun with a "
              "fresh month-end file every few months.")


def run():
    """Hold the report back until it is complete, so a refusal never leaves half a report."""
    real, buf = sys.stdout, io.StringIO()
    sys.stdout = buf
    try:
        main()
    except SystemExit as e:
        sys.stdout = real
        if e.code in (0, None):
            print(buf.getvalue(), end="")
        raise
    except Exception as e:
        sys.stdout = real
        fail(f"The script stopped on something it did not expect ({type(e).__name__}); no result was produced.")
    sys.stdout = real
    print(buf.getvalue(), end="")


if __name__ == "__main__":
    run()
