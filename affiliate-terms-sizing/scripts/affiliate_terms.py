#!/usr/bin/env python3
"""Do these affiliate terms pay? Standard library only (Python 3.8+).

Everything is worked out per customer an affiliate refers who makes a first payment.

    python affiliate_terms.py --price 29 --margin 78% --churn 5% --tiers 10%,15%,20% \\
        --months 12 --refund-rate 6% --payout-delay 60 --overlap 30% --discount 50%

  --overlap   share of referred customers who would have bought anyway. For those you pay
              commission and give a discount, and gain nothing.
  --margin    gross margin after payment and app-store fees, not before.
  --months    commission is due on every payment made within this many months of the first one.
              A monthly plan pays each month. A yearly plan pays in months 1, 13, 25 and so on, so
              1 to 12 months covers one yearly payment and 13 to 24 covers two.

Optional CSV, one row per affiliate, to look for concentration and unusual refund rates:

    affiliate,referred,paid,refunded,revenue
    a01,420,31,2,2697

  referred    sign-ups the affiliate sent
  paid        how many of those made a payment
  refunded    how many of the payers were refunded or charged back
  revenue     money from them so far

Rates are fractions (0.3) or carry a percent sign (30%). A bare 30 is refused, and so is a bare 1.
Numbers use a full stop for decimals and no thousands separators.
"""
import argparse
import csv
import io
import math
import re
import sys

VERDICTS = {
    "pay": "terms pay",
    "only": "terms pay only if overlap stays below {x}",
    "margin": "terms break the margin you want to keep",
    "lose": "terms lose money",
    "close": "too close to call",
}
CSV_SMALL = "too small to read"
MIN_PAID = 20              # payers an affiliate needs before its rates are compared
MIN_AFFILIATES = 5         # affiliates that must clear that bar
MIN_TOTAL_PAID = 200       # payers needed across the programme
ROOM = 0.20                # "terms pay" needs the break-even overlap at least this far above the stated one,
                           # and at least twice it (our rule of thumb)


OWN_AUDIENCE = 0.50        # at this overlap or above, partners mostly reach people you reach already (our rule of thumb)
FIT_NOTE = "but the fit check wins: pay for content instead"
CARRIES = 0.50             # one affiliate with this share of revenue or payers carries the programme
MAX_MONTHS = 120
HORIZON = MAX_MONTHS       # months of customer value counted by default. It is the longest commission allowed, so it never
                           # depends on --months and two commission lengths are always compared over the same life
SHORT_VIEW = 24            # the net over this many months is printed beside the verdict
MAX_VALUE = 1e12           # larger numbers are typing errors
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


class Terms:
    def __init__(self, **kw):
        self.__dict__.update(kw)

    def copy(self, **kw):
        d = dict(self.__dict__)
        d.update(kw)
        return Terms(**d)


def customer(t):
    """Expected monthly figures for one referred paying customer over the horizon.

    Returns lists by month: collected (after discount and refunds), billed (before refunds),
    list (what the same customer pays with no referral discount) and serving cost.
    """
    collected, billed, plain, serve = [], [], [], []
    keep = 1.0 - t.refund
    for m in range(1, t.horizon + 1):
        if t.annual:
            term = (m - 1) // 12
            alive = (1 - t.churn) ** (12 * term)
            due = (m - 1) % 12 == 0
            monthly = t.price / 12.0
        else:
            alive = (1 - t.churn) ** (m - 1)
            due, monthly = True, t.price
        paying = alive * (keep if m > 1 else 1.0)
        cut = 1 - t.discount if m == 1 else 1.0
        plain.append(t.price * alive * keep if due else 0.0)
        collected.append(t.price * cut * alive * keep if due else 0.0)
        billed.append(t.price * cut * paying if due else 0.0)
        serve.append(monthly * (1 - t.margin) * paying)
    return collected, billed, plain, serve


def model(t, rate):
    collected, billed, plain, serve = customer(t)
    base = collected if t.clawback else billed
    n = min(t.months, t.horizon)
    commission = rate * sum(base[:n])
    gross = sum(plain) - sum(serve)            # what the customer is worth with no programme
    discount = sum(plain) - sum(collected)
    fixed = t.fixed
    cost = commission + discount + fixed
    net = (1 - t.overlap) * gross - cost
    added = (1 - t.overlap) * (1 - t.refund)
    rev_added = (1 - t.overlap) * sum(plain)
    room = (1 - t.overlap) * gross - discount - fixed - t.keep * rev_added
    top = room / sum(base[:n]) if sum(base[:n]) > 0 else None
    return {"commission": commission, "gross": gross, "discount": discount, "fixed": fixed, "cost": cost, "net": net,
            "per_added": cost / added if added > 0 else None,
            "kept": net / rev_added if rev_added > 0 else None,
            "be_overlap": 1 - cost / gross if gross > 0 else None, "top_rate": top, "base": base}


def blended(t):
    """The rate the verdict rests on: the mix if given, else the top tier."""
    return sum(r * w for r, w in zip(t.tiers, t.mix)) if t.mix else max(t.tiers)


def offered(t):
    """The tiers customers are actually referred at."""
    return [x for x, w in zip(t.tiers, t.mix) if w > 0] if t.mix else t.tiers


def holds(t, rate):
    """Does this rate keep the margin the user asked to keep? True when none was asked for."""
    if not t.keep:
        return True
    k = model(t, rate)["kept"]
    return k is not None and k >= t.keep - 1e-9


def payments(t, months):
    """Payments that fall within this many months of the first one."""
    return (months + 11) // 12 if t.annual else months


def whole_years(months):
    return 12 * ((months + 11) // 12)


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def span(t):
    """What the commission window covers, in words."""
    n = plural(t.months, "month")
    return f"{n}, which covers {plural(payments(t, t.months), 'yearly payment')}" if t.annual else n


def base_key(t):
    r = model(t, blended(t))
    b = r["be_overlap"]
    if b is None or r["net"] < 0:
        return "lose", b
    if not all(holds(t, x) for x in offered(t)):
        return "margin", b
    if b >= max(2 * t.overlap, t.overlap + ROOM):
        return "pay", b
    return "only", b


def show_rate(x, d=1):
    if x is None or x < 0:
        return "none"
    return "over 100%" if x > 1 else pct(x, d)


def show_commission(x):
    """A highest commission. Zero means no commission works, so it is never printed as a rate."""
    if x is None or x <= 1e-9:
        return "none"
    return "under 0.1%" if x < 0.001 else show_rate(x)


def cash(t, rate):
    """Monthly cash per referred customer against having no programme, and commission owed but unpaid."""
    collected, billed, plain, serve = customer(t)
    n = t.horizon
    base = collected if t.clawback else billed
    earned = [rate * b if m < t.months else 0.0 for m, b in enumerate(base)]
    if t.annual and t.credit == "monthly":
        spread = [0.0] * len(earned)
        for m, e in enumerate(earned):
            for k in range(12):
                if e and m + k < len(spread):
                    spread[m + k] += e / 12.0
        earned = spread
    lag = math.ceil(t.delay / 30.0)
    cum = low = owed = peak = 0.0
    low_m, back = 0, None
    line = []
    for m in range(n):
        paid = earned[m - lag] if m >= lag else 0.0
        cum += (collected[m] - serve[m]) - t.overlap * (plain[m] - serve[m]) - paid - (t.fixed if m == 0 else 0.0)
        owed += earned[m] - paid
        peak = max(peak, owed)
        if cum < low - 1e-9:
            low, low_m = cum, m + 1
        line.append((m + 1, cum, owed))
    for m, c, _ in reversed(line):
        if c < 0:
            back = m + 1
            break
    return line, low, low_m, back, peak, lag


def binom_tail(k, n, p):
    """P(X >= k) for a binomial, exact, summed in logs."""
    if k <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    logs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p)
            + (n - i) * math.log(1 - p) for i in range(k, n + 1)]
    m = max(logs)
    return min(1.0, math.exp(m) * sum(math.exp(v - m) for v in logs))


def pval(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def read_affiliates(path):
    rows, ignored = load_csv(path, ["affiliate", "referred", "paid", "refunded", "revenue"], [])
    out, seen = [], set()
    for n, r in rows:
        k = r["affiliate"]
        if not k:
            fail(f"Row {n}: affiliate is blank.")
        if k.lower() in seen:
            fail(f"Row {n}: affiliate '{k}' appears twice. One row per affiliate.")
        seen.add(k.lower())
        ref, paid, back = (parse_whole(r[c], f"Row {n} {c}") for c in ("referred", "paid", "refunded"))
        if paid > ref:
            fail(f"Row {n}: '{k}' has more payers ({paid}) than referred sign-ups ({ref}).")
        if back > paid:
            fail(f"Row {n}: '{k}' has more refunds ({back}) than payers ({paid}).")
        out.append({"k": k, "ref": ref, "paid": paid, "back": back, "rev": parse_number(r["revenue"], f"Row {n} revenue")})
    return out, ignored


def outliers(rows, num_, den, ratio):
    """Affiliates whose rate is far above everyone else's. Bonferroni over the affiliates compared."""
    big = [x for x in rows if x["paid"] >= MIN_PAID]
    out = []
    for x in big:
        rn, rd = sum(z[num_] for z in rows if z is not x), sum(z[den] for z in rows if z is not x)
        if rd == 0 or x[den] == 0:
            continue
        rest, own = rn / rd, x[num_] / x[den]
        # half an event is added to the others' count, so a clean record elsewhere is not read as zero risk
        p = min(1.0, binom_tail(x[num_], x[den], (rn + 0.5) / (rd + 1)) * len(big))
        if p < 0.05 and own >= ratio * rest:
            out.append((x["k"], own, x[num_], x[den], rest, p))
    return out


def affiliate_report(path, cur):
    rows, ignored = read_affiliates(path)
    print("## Your affiliates\n")
    if ignored:
        print(f"Columns not used: {', '.join(ignored)}.\n")
    paid, rev = sum(x["paid"] for x in rows), sum(x["rev"] for x in rows)
    big = [x for x in rows if x["paid"] >= MIN_PAID]
    print(f"{plural(len(rows), 'affiliate')}, {sum(x['ref'] for x in rows):,} referred sign-ups, {paid:,} payers, "
          f"{money(rev, cur)} revenue.\n")
    # Shares are plain counts of what the file holds, so they are printed even when rates are too thin to compare.
    order = sorted(rows, key=lambda x: (-x["rev"], x["k"]))
    first = min(rows, key=lambda x: (-x["paid"], x["k"]))
    shares = []
    if rev > 0:
        run_, half = 0.0, 0
        for x in order:
            run_ += x["rev"]
            half += 1
            if run_ >= rev / 2:
                break
        shares.append((order[0]["rev"] / rev, order[0]["k"], "revenue"))
        print(f"- **Concentration:** the largest affiliate, {order[0]['k']}, brings {pct(order[0]['rev'] / rev, 0)} of "
              f"revenue. {half} of {len(rows)} bring half of it. {sum(1 for x in rows if x['paid'] == 0)} brought no "
              "payer.")
    if paid > 0:
        shares.append((first["paid"] / paid, first["k"], "payers"))
        print(f"- **Most payers:** {first['k']}, with {first['paid']:,} of {paid:,} ({pct(first['paid'] / paid, 0)}).")
    else:
        print("- **Most payers:** no affiliate has brought a payer yet.")
    heavy = [z for z in shares if z[0] >= CARRIES]
    if heavy:
        s, k, what = max(heavy)
        print(f"- **Warning: {k} carries the programme**, with {pct(s, 0)} of {what}. Totals for the programme are mostly "
              "this one affiliate. Agree terms with them directly, check where their clicks come from, and plan for what "
              "happens if they leave.")
    if paid < MIN_TOTAL_PAID or len(big) < MIN_AFFILIATES:
        print(f"\n**Affiliate file: {CSV_SMALL}** for comparing refund and pay rates. It has {plural(paid, 'payer')} and "
              f"{plural(len(big), 'affiliate')} with {MIN_PAID} or more. Comparing them needs {MIN_TOTAL_PAID} payers and "
              f"{MIN_AFFILIATES} such affiliates.\n")
        return
    back = sum(x["back"] for x in rows)
    print(f"- **Refunds:** {back} of {paid:,} payers ({pct(back / paid)}). Compare this with the --refund-rate used "
          "above.")
    print()
    for title, found, what, why in (
            ("Refund rate at least twice everyone else's", outliers(rows, "back", "paid", 2.0), "refunded",
             "Hold their next payout and look at the orders before you decide anything."),
            ("Sign-ups pay at least twice as often as everyone else's", outliers(rows, "paid", "ref", 2.0), "paid",
             "This can be a very good affiliate. It can also be one that catches people already about to buy, through "
             "coupon pages or ads on your name. Check where the clicks come from.")):
        print(f"**{title}:**" + ("" if found else " none stand out."))
        if found:
            print()
        for k, own, a, b, rest, p in found:
            print(f"- {k}: {a} of {b} {what} ({pct(own)}) against {pct(rest)} for the rest, p {'' if p < 0.001 else '= '}"
                  f"{pval(p)}")
        if found:
            print(f"\n{why}")
        print()
    print(f"Only the {len(big)} affiliates with {MIN_PAID} or more payers are compared, and p-values are corrected for "
          "that many comparisons. Affiliates differ for honest reasons, so a flag is a reason to look, not proof.\n")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("--price", required=True, help="plan price per billing period, before any discount")
    p.add_argument("--period", default="month", choices=["month", "year"], help="billing period of that price (default month)")
    p.add_argument("--margin", required=True, help="gross margin on the undiscounted price, after payment and app-store fees")
    p.add_argument("--churn", required=True, help="share of paying customers lost each month")
    p.add_argument("--tiers", required=True, help="commission rates, for example 10%%,15%%,20%%")
    p.add_argument("--tier-mix", default="", help="share of referred customers at each rate, same order, adding to 100%%")
    p.add_argument("--months", required=True, help="commission is due on every payment within this many months of the first; a "
                   "yearly plan pays in months 1, 13, 25 (at most 120)")
    p.add_argument("--refund-rate", required=True, help="share of referred payers refunded on their first payment")
    p.add_argument("--payout-delay", required=True, help="days between earning a commission and being paid it")
    p.add_argument("--overlap", required=True, help="share of referred customers who would have bought anyway")
    p.add_argument("--discount", default="0", help="discount on the referred user's first payment (default none)")
    p.add_argument("--refund-window", help="days a customer has to ask for a refund, to check against the payout delay")
    p.add_argument("--clawback", default="yes", choices=["yes", "no"], help="is commission cancelled on refunds? (default yes)")
    p.add_argument("--annual-credit", default="monthly", choices=["monthly", "upfront"],
                   help="with --period year: commission credited in 12 parts or all at once (default monthly)")
    p.add_argument("--fixed-cost", default="0", help="programme running cost per referred customer: software, staff (default 0)")
    p.add_argument("--keep-margin", default="0", help="margin to keep on added revenue; a tier below it cannot pass (default 0)")
    p.add_argument("--horizon", help="months of customer value counted (default 120, whatever --months is, so that "
                   "commission lengths can be compared)")
    p.add_argument("--affiliates", help="optional CSV of affiliates")
    p.add_argument("--currency", default="", help="code printed before money, for example EUR (default none)")
    a = p.parse_args()

    if a.affiliates is not None and not a.affiliates.strip():
        fail("--affiliates is blank; give the path of a CSV file or leave the flag out.")
    cur = check_currency(a.currency)
    tiers = [parse_rate(x, "--tiers entry") for x in a.tiers.split(",")]
    mix = [parse_rate(x, "--tier-mix entry") for x in a.tier_mix.split(",")] if a.tier_mix.strip() else None
    if mix is not None and len(mix) != len(tiers):
        fail(f"--tier-mix has {len(mix)} entries and --tiers has {len(tiers)}; give one share per tier.")
    if mix is not None and abs(sum(mix) - 1) > 0.005:
        fail(f"--tier-mix adds up to {pct(sum(mix))}; it must add up to 100%.")
    if a.annual_credit == "upfront" and a.period != "year":
        fail("--annual-credit upfront only applies with --period year.")
    months = parse_whole(a.months, "--months", 1)
    if months > MAX_MONTHS:
        fail(f"--months is {months}; give at most {MAX_MONTHS}, and use {MAX_MONTHS} for commission with no end date.")
    t = Terms(price=parse_positive(a.price, "--price"), annual=a.period == "year",
              margin=parse_rate(a.margin, "--margin"), churn=parse_rate(a.churn, "--churn"), tiers=tiers, mix=mix,
              months=months, refund=parse_rate(a.refund_rate, "--refund-rate"),
              delay=parse_whole(a.payout_delay, "--payout-delay"), overlap=parse_rate(a.overlap, "--overlap"),
              discount=parse_rate(a.discount, "--discount"), clawback=a.clawback == "yes", credit=a.annual_credit,
              fixed=parse_number(a.fixed_cost, "--fixed-cost"), keep=parse_rate(a.keep_margin, "--keep-margin"),
              horizon=parse_whole(a.horizon, "--horizon", 1) if a.horizon is not None else HORIZON)
    if t.margin == 0:
        fail("--margin is 0; with no margin there is nothing to share with an affiliate.")
    if t.refund == 1:
        fail("--refund-rate is 100%; no referred customer is kept, so there is nothing to model.")
    if t.horizon > MAX_MONTHS:
        fail(f"--horizon is {t.horizon}; count at most {MAX_MONTHS} months of customer value.")
    if t.annual and t.horizon % 12:
        fail(f"--horizon is {t.horizon}; with --period year count whole years, such as {whole_years(t.horizon)}.")
    window = parse_whole(a.refund_window, "--refund-window") if a.refund_window is not None else None

    rate = blended(t)
    r = model(t, rate)
    key, be = base_key(t)
    knobs = [("price", "price"), ("gross margin", "margin"), ("monthly churn", "churn"), ("overlap", "overlap"),
             ("refund rate", "refund"), ("first-payment discount", "discount"), ("commission rate", "tiers")]
    if t.fixed:
        knobs.append(("fixed cost", "fixed"))

    def moved(at, f):
        if at == "tiers":
            return t.copy(tiers=[min(1.0, x * f) for x in t.tiers])
        v = getattr(t, at) * f
        return t.copy(**{at: min(v, 0.999 if at == "refund" else 1.0) if at not in ("price", "fixed") else v})

    base, flips, slips, bes, weaker = key, [], [], [], False
    for lab, at in knobs:
        ks = [base_key(moved(at, f)) for f in (1 - CLOSE_FLIP, 1 + CLOSE_FLIP)]
        bes += [b for _, b in ks if b is not None]
        kinds = [k for k, _ in ks]
        if base == "margin":
            # Losing money breaks the margin too, so only a move to a yes changes the answer.
            if any(k in ("pay", "only") for k in kinds):
                slips.append(lab)
        elif any((k == "lose") != (base == "lose") for k in kinds):
            flips.append(lab)
        elif "margin" in kinds and base != "lose":
            slips.append(lab)
        elif base == "pay" and "only" in kinds:
            weaker = True          # the weaker statement is the one that survives a 10% move
    if flips or slips:
        key = "close"
    elif weaker:
        key = "only"
    own = t.overlap >= OWN_AUDIENCE - 1e-9

    print("# Affiliate terms\n")
    every = "year" if t.annual else "month"
    print(f"Per referred customer who makes a first payment. Plan {money(t.price, cur)} a {every}; commission for "
          f"{span(t)}; value counted over {plural(t.horizon, 'month')}.\n")
    print(f"## Verdict: {VERDICTS[key].format(x=pct(math.floor(max(0.0, be or 0.0) * 100) / 100, 0))}"
          + (f" ({FIT_NOTE})" if own else "") + "\n")
    print(f"Customer value is counted over {plural(t.horizon, 'month')}, "
          + ("the default for every commission length, so two lengths can be compared." if a.horizon is None else
             "as set with --horizon. Use the same figure when you compare two commission lengths.")
          + (f" Customers leave at the churn you entered, so {pct((1 - t.churn) ** SHORT_VIEW, 0)} are still paying after "
             f"{SHORT_VIEW} months." if t.horizon > SHORT_VIEW and not t.annual else ""))
    if t.horizon > SHORT_VIEW:
        early = model(t.copy(horizon=SHORT_VIEW), rate)["net"]
        print(f"Over the first {SHORT_VIEW} months alone the net is {money(early, cur)} per referred customer"
              + (", so the gain rests on customers who stay longer than that." if early < 0 <= r["net"] else "."))
    print()
    if own:
        print(f"**Fit check first.** You put overlap at {pct(t.overlap)}. At {pct(OWN_AUDIENCE, 0)} or more, at least half of "
              "what these partners send you was coming anyway, so they mostly reach your own audience. Do not open the "
              "programme to them, whatever the sums below say. Pay a fixed fee per approved post instead, with disclosure. "
              f"Come back to commission if a test shows overlap below {pct(OWN_AUDIENCE, 0)}.\n")
    if t.months > t.horizon:
        full = model(t.copy(horizon=whole_years(t.months) if t.annual else t.months), rate)
        print(f"**Commission is undercounted here.** It runs for {plural(t.months, 'month')} and --horizon stops at "
              f"{t.horizon}, so what is paid and earned after that is left out of every figure. Counted over the full "
              f"{t.months} months, commission is {money(full['commission'], cur)} and the net is {money(full['net'], cur)} "
              f"per referred customer. Leave --horizon out to count {HORIZON} months.\n")
    if t.mix:
        print(f"This rests on the blended rate of {pct(rate)} from the tier mix.")
    elif len(tiers) > 1:
        print(f"This rests on the top tier, {pct(rate)}, because no --tier-mix was given.")
    if key == "close":
        what = []
        if flips:
            what.append(f"a 10% move in {join_labels(flips)} turns a gain into a loss or back")
        if slips:
            what.append(f"a 10% move in {join_labels(slips)} takes a tier across that margin line")
        side = "" if not slips else (" and " + ("breaks" if base == "margin" else "keeps") + f" the {pct(t.keep)} margin")
        print(f"The base case leaves {money(r['net'], cur)} per referred customer{side}, but " + ", and ".join(what) + ".")
    elif key == "margin":
        print(f"Each referred customer leaves {money(r['net'], cur)}, so the terms make money, but not at the "
              f"{pct(t.keep)} margin you asked to keep on added revenue.")
    elif key == "lose":
        print(f"Each referred customer leaves {money(r['net'], cur)} against having no programme. "
              + (f"The same terms would pay if fewer than {show_rate(be)} would have bought anyway."
                 if be is not None and be > 0 else "They lose even if every customer is one you would not have had."))
    elif key == "only":
        print(f"At the stated overlap of {pct(t.overlap)} each referred customer leaves {money(r['net'], cur)}. That "
              f"turns negative at {show_rate(be)}. When one input moves 10%, that line moves between "
              f"{show_rate(max(0.0, min(bes)))} and {show_rate(max(bes))}."
              + ("" if own else " Measure the overlap before you scale."))
    else:
        print(f"At the stated overlap of {pct(t.overlap)} each referred customer leaves {money(r['net'], cur)}, and the "
              f"terms still pay until overlap reaches {show_rate(be)}.")
    if t.keep:
        good = [pct(x) for x in tiers if holds(t, x)]
        bad = [pct(x) for x in tiers if not holds(t, x)]
        print(f"\n**Margin of {pct(t.keep)}:** "
              + (f"held by the {join_labels(good)} tier{'s' if len(good) > 1 else ''}" if good else "no tier holds it")
              + (f"{', and' if good else ':'} broken by {join_labels(bad)}" if bad else "")
              + f", at {pct(t.overlap)} overlap."
              + (" Drop the tiers that break it, or cut another cost." if bad and good else ""))
    print()

    print("## Where the money goes\n")
    print("| Per referred customer | Value |")
    print("|---|---|")
    print(f"| Gross profit if they pay the list price, after refunds, over {t.horizon} months | {money(r['gross'], cur)} |")
    print(f"| Of which you would have had anyway ({pct(t.overlap)} overlap) | {money(t.overlap * r['gross'], cur)} |")
    print(f"| Commission at {pct(rate)} | {money(r['commission'], cur)} |")
    print(f"| First-payment discount | {money(r['discount'], cur)} |")
    if t.fixed:
        print(f"| Programme running cost | {money(t.fixed, cur)} |")
    print(f"| **Net added by the programme** | **{money(r['net'], cur)}** |")
    print(f"| Cost per added customer (kept past refund, not coming anyway) | "
          f"{money(r['per_added'], cur) if r['per_added'] is not None else 'none are added'} |")
    print(f"| Margin kept on added revenue (gross margin is {pct(t.margin)}) | "
          f"{pct(r['kept']) if r['kept'] is not None else 'no added revenue'} |")
    print()

    print("## By tier\n")
    keep_head = f" Holds {pct(t.keep)}? |" if t.keep else ""
    print("| Commission | Net per referred customer | Cost per added customer | Margin kept | Stops paying at overlap |"
          + keep_head)
    print("|---|---|---|---|---|" + ("---|" if t.keep else ""))
    for x in tiers:
        z = model(t, x)
        print(f"| {pct(x)} | {money(z['net'], cur)} | "
              f"{money(z['per_added'], cur) if z['per_added'] is not None else 'none added'} | "
              f"{pct(z['kept']) if z['kept'] is not None else 'none'} | "
              f"{show_rate(z['be_overlap']) if (z['be_overlap'] or 0) > 0 else 'any overlap'} |"
              + ((" yes |" if holds(t, x) else " no |") if t.keep else ""))
    losers = [pct(x) for x in tiers if model(t, x)["net"] < 0]
    if losers and key != "lose":
        print(f"\nOn its own, the {join_labels(losers)} tier loses money at this overlap.")
    print()

    print("## Highest commission you can pay\n")
    be_rate = model(t.copy(keep=0.0), rate)["top_rate"]
    counted = span(t.copy(months=min(t.months, t.horizon)))
    if be_rate is None:
        print("- There is nothing to pay commission on: the discount takes the whole of every payment in the window.")
    elif be_rate <= 1e-9:
        print("- **No commission breaks even.** " + ("Every referred customer would have come anyway." if t.overlap >= 1 else
              "The other costs and the overlap already use up what the customer brings."))
    else:
        print(f"- To break even: {show_commission(be_rate)} for {counted}.")
        if t.horizon > 24:
            short = t.copy(keep=0.0, horizon=24, months=min(t.months, 24))
            be24 = model(short, rate)["top_rate"]
            if be24 is not None:
                print("- Counting only the first 24 months of customer value: "
                      + (show_commission(be24) if be24 > 1e-9 else "no commission breaks even")
                      + ". Use this figure until you have measured churn over more than a year.")
    if t.keep:
        x = r["top_rate"]
        print(f"- To keep a {pct(t.keep)} margin on added revenue: "
              + (f"{show_commission(x)} for {counted}." if x is not None and x > 1e-9 else "no commission does it."))
    if t.annual:
        n = payments(t, t.months)
        print(f"- Commission falls on each yearly payment made within {plural(t.months, 'month')} of the first: "
              f"{plural(n, 'payment')} here. Any length from {12 * n - 11} to {12 * n} months costs the same.")
    print("\n| Overlap | Break-even commission | Net per referred customer at " + pct(rate) + " |")
    print("|---|---|---|")
    for o in sorted({0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, round(t.overlap, 6)}):
        z = model(t.copy(overlap=o, keep=0.0), rate)
        mark = " (stated)" if abs(o - t.overlap) < 1e-6 else ""
        print(f"| {pct(o, 0 if abs(o * 100 - round(o * 100)) < 1e-6 else 1)}{mark} | {show_commission(z['top_rate'])} | "
              f"{money(z['net'], cur)} |")
    print()

    print("## Cash timing\n")
    line, low, low_m, back, peak, lag = cash(t, rate)
    print("| Month | Cash so far, against no programme | Commission earned but not yet paid |")
    print("|---|---|---|")
    for m, c, owed in line:
        if m in (1, 2, 3, 4, 6, 12, 18, 24, 36, 48, 60, 72, 84, 96, 108, 120):
            print(f"| {m} | {money(c, cur)} | {money(owed, cur)} |")
    print()
    if low < 0:
        print(f"- The programme is furthest behind in month {low_m}, at {money(low, cur)} per referred customer"
              + (f", and ahead for good from month {back}." if back and back <= len(line) else
                 f", and still behind at month {len(line)}."))
    else:
        print("- It is never behind on cash in this view.")
    print(f"- At its peak you owe {money(peak, cur)} per referred customer in commission not yet paid. Book it as a debt.")
    if t.annual:
        print(f"- Annual plans: commission is credited {'in 12 monthly parts' if t.credit == 'monthly' else 'all at once'}. "
              "Say so in the same words on the sign-up page and in the terms.")
    if window is not None:
        gap = t.delay - window
        if not t.clawback:
            then = ("Refunds are known before you pay, but with no clawback you pay on them all the same." if gap >= 0 else
                    f"You pay {plural(-gap, 'day')} before refunds close, and with no clawback you cannot ask for it back.")
        elif gap >= 0:
            then = "Refunds are known before you pay, so little needs clawing back."
        else:
            then = f"You pay {plural(-gap, 'day')} before refunds close, so you will be asking affiliates for money back."
        print(f"- Payout comes {plural(t.delay, 'day')} after it is earned and refunds close after {window}. {then}")
    if not t.clawback:
        lost = r["commission"] - model(t.copy(clawback=True), rate)["commission"]
        print(f"- Commission paid on refunded orders costs {money(lost, cur)} per referred customer.")
    print()

    print("## What the answer depends on\n")
    print("| Input | Net per referred customer, 25% lower | 25% higher |")
    print("|---|---|---|")
    swings = []
    for lab, at in knobs:
        lo, hi = moved(at, 1 - SENS), moved(at, 1 + SENS)
        x, y = model(lo, blended(lo))["net"], model(hi, blended(hi))["net"]
        swings.append((abs(x - y), lab))
        print(f"| {lab} | {money(x, cur)} | {money(y, cur)} |")
    top = max(s for s, _ in swings)
    lead = [lab for s, lab in swings if abs(s - top) <= 1e-7 * max(top, 1e-9)]
    print(f"\nThe net moves most with **{join_labels(lead)}**. Rates stop at 100% in this table.\n")

    if a.affiliates is not None:
        affiliate_report(a.affiliates, cur)

    print("## What this does not show\n")
    print("- The overlap itself. It is an input here, and usually a guess until you test it.")
    print("- Whether affiliate customers leave sooner than others. The churn you entered is used for all of them.")
    print("- How many affiliates will join, or what they will send.")
    print(f"- Value after month {t.horizon}, or upgrades and extra spend.")
    print("- A tested safety margin. \"Terms pay\" asks for a break-even overlap of twice your figure and "
          f"{ROOM * 100:.0f} points above it. That is our rule of thumb, and so is the {pct(OWN_AUDIENCE, 0)} fit-check line.")
    if t.annual:
        print("- Mid-year cancellations. Annual customers are assumed to leave only at renewal.")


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
