#!/usr/bin/env python3
"""Did a dated sale add revenue, or only move it? Standard library only (Python 3.8+).

Two CSV files. Daily revenue, one row per day with no gaps:

    date,amount
    2026-01-01,2140.50

  date     YYYY-MM-DD
  amount   money from NEW purchases that day, after discounts (or a count of new paid
           subscriptions). Leave renewals out: a sale does not cause them.
           Write 0 for a day with no sales.

Sales, one row per sale:

    name,start,end,discount,deadline_honoured
    Spring sale,2026-03-09,2026-03-15,35%,yes

  start, end          first and last day, YYYY-MM-DD, both included
  discount            the headline discount, 0.35 or 35%
  deadline_honoured   yes if the offer ended when buyers were told it would, no if not

    python sale_readout.py daily.csv sales.csv --currency USD

    python sale_readout.py daily.csv sales.csv --since 2026-06-01

The baseline is steady percentage growth (or decline) through days with no sale effect, with
one level per weekday, and an allowance for the growth rate changing pace. Days just before a
sale (buyers waiting) and after it (buyers already served) count towards the sale, not towards
the baseline.
"""
import argparse
import csv
import datetime
import io
import math
import re
import statistics
import sys

VERDICTS = {
    "added": "added revenue beyond pull-forward",
    "moved": "mostly moved purchases forward",
    "lost": "lost revenue against the baseline",
    "cannot": "cannot tell",
}
OVERALL_TOO_OFTEN = "on sale too often to read a baseline"
MIN_DAYS = 56              # shorter files are too small to read
MIN_CLEAN = 28             # clean days needed to draw a baseline
MIN_CLEAN_BEFORE = 14      # of which before the sale
MIN_AFTER = 14             # days that must be seen after a sale before the dip can be judged
MAX_SALE_SHARE = 1 / 3     # more days on sale than this and the baseline is not a normal price
HALF_BACK = 0.5            # share of the lift lost again that counts as "mostly moved"
MAX_DAYS = 3660            # longest stretch a flag may ask for
# These limits (56, 28, 14 and 14 days, one third, one half) are our rules of thumb, not published standards.
DEEPER_WITHIN = 30         # a deeper sale this soon after a deadline undoes the deadline
DRIFT = 0.01               # allowance for growth changing pace: the usual size (one standard deviation) of the
                           # curve in log revenue, per 30 days squared. It lets growth move from, say, 5.0% to
                           # 4.5% a week within a month. Used where a sale has few normal days after it
TURN = 0.04                # the same allowance for a change that starts only after the last normal day, such as a season
                           # turning: usually about 4% of the baseline 30 days on, and four times that 60 days on
BOTH_SIDES = 42            # with this many sale-free days on each side, the days around the sale show how growth bent
TRIAL_STEP = 5             # days between trial windows; not a multiple of 7, so that they start on every weekday
TRIAL_FILL = 1 / 3         # share of the real sale's normal days that a trial window must have on each side
TRIAL_PART = 0.5           # share of a trial window's own days that must be sale-free
MIN_TRIALS = 5             # trial windows needed to see how far the baseline goes wrong by itself
MIN_TRIALS_FORWARD = 16    # and when the baseline is carried forward past the last normal day, where a turn hurts most
TRIAL_LEVEL = 0.95         # share of trial windows whose size sets the bar
FORWARD_TIMES = 2.0        # a net read from a baseline carried forward must be this many times the bar: a turn just after
                           # the last normal day can be sharper than any the file has shown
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
    if math.isinf(x) or abs(x) > 1e12:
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
    if x > MAX_DAYS:
        fail(f"{name} is {str(text).strip()}, which is too many days; the most accepted is {MAX_DAYS:,}.")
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
        fail(f"{name} is {s}, which is ambiguous. Give a rate as a fraction (0.35) or with a percent sign (35%).")
    return x


def check_currency(text):
    s = str(text).strip()
    if not s:
        fail("--currency is empty; give it a value or leave the flag out.")
    if not re.match(r"^[A-Za-z]{2,5}$", s):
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


def parse_date(text, name):
    s = str(text).strip()
    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", s):
        fail(f"{name} is '{s}'; write every date as YYYY-MM-DD, for example 2026-03-09.")
    try:
        return datetime.date(int(s[:4]), int(s[5:7]), int(s[8:]))
    except ValueError:
        fail(f"{name} is '{s}', which is not a real date.")


def read_daily(path):
    rows, ignored = load_csv(path, ["date", "amount"], [])
    days = {}
    for n, r in rows:
        d = parse_date(r["date"], f"Row {n} date")
        if d in days:
            fail(f"Row {n}: {d} appears twice in {path}. One row per day.")
        days[d] = parse_number(r["amount"], f"Row {n} amount")
    first, last = min(days), max(days)
    for i in range((last - first).days + 1):
        d = first + datetime.timedelta(days=i)
        if d not in days:
            fail(f"{path} has no row for {d}. Every day needs a row; write 0 if nothing was sold.")
    if not any(days.values()):
        fail(f"Every amount in {path} is 0, so there is nothing to read.")
    return first, [days[first + datetime.timedelta(days=i)] for i in range((last - first).days + 1)], ignored


def read_sales(path, first):
    rows, ignored = load_csv(path, ["name", "start", "end", "discount", "deadline_honoured"], [])
    out, names = [], set()
    for n, r in rows:
        if not r["name"]:
            fail(f"Row {n}: name is blank.")
        if re.search(r"[|\x00-\x1f]", r["name"]):
            fail(f"Row {n}: the sale name holds a | sign or a line break, which would break the tables. Use plain text.")
        if r["name"].lower() in names:
            fail(f"Row {n}: the sale name '{r['name']}' appears twice in {path}. Give each sale its own name.")
        names.add(r["name"].lower())
        s, e = parse_date(r["start"], f"Row {n} start"), parse_date(r["end"], f"Row {n} end")
        if e < s:
            fail(f"Row {n}: '{r['name']}' ends ({e}) before it starts ({s}).")
        h = r["deadline_honoured"].lower()
        if h not in ("yes", "no"):
            fail(f"Row {n}: deadline_honoured is '{r['deadline_honoured']}'; write yes or no.")
        out.append({"name": r["name"], "start": s, "end": e, "s": (s - first).days, "e": (e - first).days,
                    "discount": parse_rate(r["discount"], f"Row {n} discount"), "kept": h == "yes"})
    out.sort(key=lambda x: (x["s"], x["e"]))
    return out, ignored


def merge(sales, gap):
    """Sales that overlap or sit fewer than `gap` days apart cannot be told apart: read them as one campaign."""
    blocks = []
    for x in sales:
        if blocks and x["s"] - blocks[-1]["e"] - 1 < gap:
            blocks[-1]["e"] = max(blocks[-1]["e"], x["e"])
            blocks[-1]["names"].append(x["name"])
        else:
            blocks.append({"s": x["s"], "e": x["e"], "names": [x["name"]]})
    return blocks


def invert(m):
    n = len(m)
    a = [list(row) + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(m)]
    for c in range(n):
        p = max(range(c, n), key=lambda i: abs(a[i][c]))
        if abs(a[p][c]) < 1e-10:
            return None
        a[c], a[p] = a[p], a[c]
        d = a[c][c]
        a[c] = [v / d for v in a[c]]
        for i in range(n):
            if i != c and a[i][c]:
                f = a[i][c]
                a[i] = [v - f * w for v, w in zip(a[i], a[c])]
    return [row[n:] for row in a]


def t_quantile(p, df):
    """Student t quantile from the normal one (Cornish-Fisher expansion; good to 1% from about 10 df)."""
    z = statistics.NormalDist().inv_cdf(p)
    return (z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)
            + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * df ** 3))


def features(t, centre, wd0, bends):
    """Seven weekday levels, then powers of time: growth, change in growth, and finer bends when bends is 4."""
    x = [0.0] * (7 + bends)
    x[(wd0 + t) % 7] = 1.0
    for i in range(bends):
        x[7 + i] = ((t - centre) / 30.0) ** (i + 1)
    return x


def cross(rows, w):
    """Sum of w * x * x' over feature rows, using that only one weekday entry in each row is set."""
    p = len(rows[0][1])
    m = [[0.0] * p for _ in range(p)]
    for (k, x), v in zip(rows, w):
        m[k][k] += v
        for i in range(7, p):
            m[k][i] += v * x[i]
            for j in range(i, p):
                m[i][j] += v * x[i] * x[j]
    for i in range(p):
        for j in range(i):
            m[i][j] = m[j][i]
    return m


def product(a, b):
    p = range(len(a))
    return [[sum(a[i][k] * b[k][j] for k in p) for j in p] for i in p]


def level(beta, k, x):
    return math.exp(min(50.0, max(-50.0, beta[k] + sum(beta[i] * x[i] for i in range(7, len(x))))))


def fit_log(rows, y, ridge, start):
    """Fit log(expected amount) = weekday level + a smooth trend. Zero days are allowed.

    Poisson estimating equations, which keep fitted and actual totals equal. `ridge` holds back the change in
    growth. Returns (coefficients, fitted values, inverse information) or None if it does not settle."""
    beta, p = list(start), len(start)
    for _ in range(60):
        mu = [level(beta, k, x) for k, x in rows]
        info = cross(rows, mu)
        info[8][8] += ridge
        inv = invert(info)
        if inv is None:
            return None
        g = [0.0] * p
        for (k, x), a, m in zip(rows, y, mu):
            g[k] += a - m
            for i in range(7, p):
                g[i] += (a - m) * x[i]
        g[8] -= ridge * beta[8]
        step = [sum(inv[i][j] * g[j] for j in range(p)) for i in range(p)]
        big = max(abs(v) for v in step)
        scale = min(1.0, 1.0 / big) if big > 0 else 1.0
        beta = [b + scale * v for b, v in zip(beta, step)]
        if big < 1e-8:
            return beta, mu, inv
    return None


def windows(blocks, n, before, after, off_before, off_after):
    """The stretch of days credited to each campaign, and the days no sale touches.

    off_before and off_after are the days kept out of the baseline. They are never fewer than the days counted, and
    counting fewer days does not turn the rest into normal days."""
    out, dirty = [], set()
    for i, b in enumerate(blocks):
        lead = max(b["s"] - before, blocks[i - 1]["e"] + 1 if i else 0, 0)
        stop = b["e"] + after
        if i + 1 < len(blocks):
            stop = min(stop, max(b["e"], blocks[i + 1]["s"] - 1 - before))
        out.append((lead, min(stop, n - 1)))
        # days in either stretch are kept out of the baseline even where another campaign claims them
        dirty.update(range(b["s"] - off_before, b["e"] + off_after + 1))
    return out, [t for t in range(n) if t not in dirty]


def read_block(y, b, win, clean, reach, wd0, conf, slack, only=None):
    """Fit the baseline around one campaign and measure the days before, inside and after it.

    With `only`, days outside that set are not measured."""
    n = len(y)
    if b["s"] < 0 or b["e"] > n - 1:
        return {"why": "the daily file does not cover the whole sale"}
    lead, stop = win
    drift, turn = DRIFT * slack, TURN * slack
    fit = [t for t in clean if b["s"] - reach <= t <= b["e"] + reach]
    ahead = sum(1 for t in fit if t < b["s"])
    if ahead < MIN_CLEAN_BEFORE:
        return {"why": f"only {ahead} sale-free days before it to draw a baseline from (it needs {MIN_CLEAN_BEFORE})"}
    if len(fit) < MIN_CLEAN:
        return {"why": f"only {len(fit)} sale-free days before and after it to draw a baseline from (it needs "
                       f"{MIN_CLEAN})"}
    groups = [[y[t] for t in fit if (wd0 + t) % 7 == k] for k in range(7)]
    if any(len(g) < 2 for g in groups):
        return {"why": "some weekday has fewer than two sale-free days around it"}
    unit = sum(sum(g) for g in groups) / len(fit)
    if unit <= 0:
        return {"why": "the sale-free days around it brought in nothing"}
    shut = {k for k in range(7) if not any(groups[k])}      # closed on this weekday: its baseline is zero
    used = [t for t in fit if (wd0 + t) % 7 not in shut]
    centre = (b["s"] + b["e"]) / 2
    # between two stretches of normal days the trend may bend freely; carried past the last one, it may not
    bends = 4 if min(ahead, len(fit) - ahead) >= BOTH_SIDES else 2
    p = 7 + bends
    rows = [((wd0 + t) % 7, features(t, centre, wd0, bends)) for t in used]
    # a closed weekday has no level to fit; one weightless stand-in row keeps the equations solvable
    stand = [(k, [1.0 if i == k else 0.0 for i in range(p)]) for k in sorted(shut)]
    obs = [y[t] / unit for t in used] + [1.0] * len(stand)
    start = [math.log(statistics.fmean(g) / unit) if any(g) else 0.0 for g in groups] + [0.0] * bends
    first = fit_log(rows + stand, obs, 0.0, start)
    if first is None:
        return {"why": "the sale-free days around it cannot support a baseline"}
    m = len(used)
    df = m - (p - len(shut))
    if df < 10:
        return {"why": "too few open days around it for a baseline"}

    def spread(mu):
        """Noise as a share of the expected amount, widened because good and bad days come in runs."""
        res = {t: obs[i] - mu[i] for i, t in enumerate(used)}
        phi = sum(v * v for v in res.values()) / sum(v * v for v in mu[:m]) * m / df
        rel = {t: res[t] / mu[i] for i, t in enumerate(used)}
        var = sum(v * v for v in rel.values()) / m
        pairs = [(rel[t], rel[t + 1]) for t in used if t + 1 in rel]
        rho = 0.0
        if len(pairs) >= 10 and var > 0:
            rho = min(0.8, max(0.0, sum(p * q for p, q in pairs) / len(pairs) / var))
        return phi * (1 + rho) / (1 - rho)

    def covariance(inv, mu, phi):
        meat = cross(rows, [phi * v * v for v in mu[:m]])
        return product(product(inv, meat), inv)
    beta, mu, inv = first
    phi = spread(mu)
    cov = covariance(inv, mu, phi)
    if bends == 2:
        # hold the change in growth towards zero, by as much as the data leave it uncertain
        ridge = cov[8][8] / drift ** 2 / inv[8][8]
        second = fit_log(rows + stand, obs, ridge, beta)
        if second is None:
            return {"why": "the sale-free days around it cannot support a baseline"}
        beta, mu, inv = second
        phi = spread(mu)
        cov = covariance(inv, mu, phi)
        pull = [ridge * drift * inv[i][8] for i in range(p)]     # what holding it back may have cost
        cov = [[cov[i][j] + pull[i] * pull[j] for j in range(p)] for i in range(p)]
    crit = t_quantile(1 - (1 - conf) / 2, df)

    edge = max(fit) if len(fit) - ahead < MIN_CLEAN_BEFORE else None    # the baseline is carried forward from here

    def total(days):
        days = [t for t in days if only is None or t in only]
        far, base, noise, s = 0.0, 0.0, 0.0, [0.0] * p
        for t in days:
            k = (wd0 + t) % 7
            if k in shut:
                continue
            x = features(t, centre, wd0, bends)
            v = level(beta, k, x)
            base += v
            noise += v * v
            if edge is not None and t > edge:
                far += v * ((t - edge) / 30.0) ** 2
            for i in [k] + list(range(7, p)):
                s[i] += v * x[i]
        q = sum(s[i] * cov[i][j] * s[j] for i in range(p) for j in range(p))
        act = sum(y[t] for t in days)
        return {"act": act, "base": base * unit, "eff": act - base * unit,
                "half": crit * math.sqrt(max(0.0, phi * noise + q) + (turn * far) ** 2) * unit, "n": len(days)}
    r = {"why": None, "before": total(list(range(lead, b["s"]))), "sale": total(list(range(b["s"], b["e"] + 1))),
         "after": total(list(range(b["e"] + 1, stop + 1))), "net": total(list(range(lead, stop + 1))),
         "behind": len(fit) - ahead, "growth": math.exp(beta[7] * 7 / 30) - 1}
    r["dip"] = total(list(range(lead, b["s"])) + list(range(b["e"] + 1, stop + 1)))
    if r["sale"]["base"] <= 0 or r["net"]["base"] <= 0:
        return {"why": "it ran only on weekdays that normally bring in nothing, so there is no baseline for it"}
    return r


def trial_windows(y, b, win, clean, reach, wd0, conf):
    """What this baseline calls an effect when nothing happened.

    The same estimate is made for windows shaped like the sale (same length, same days counted around it) placed across
    the days no sale touches, with no days after the window if the real sale has none. Returns how many fitted, and for
    the lift, the dip and the net the size, as a share of baseline, that 95% of them stay within; also the share of them
    whose net interval leaves out zero."""
    normal, n = set(clean), len(y)
    near = [t for t in clean if b["s"] - reach <= t <= b["e"] + reach]
    ahead = sum(1 for t in near if t < b["s"])
    behind = len(near) - ahead
    pre, length, post = b["s"] - win[0], b["e"] - b["s"], win[1] - b["e"]
    seen, false = [], 0
    for s in range(pre, n - length - post, TRIAL_STEP):
        e = s + length
        lead, stop = s - pre, e + post
        if (any(t not in normal for t in range(s, e + 1))
                or sum(t in normal for t in range(lead, stop + 1)) < TRIAL_PART * (stop - lead + 1)):
            continue
        fit = [t for t in clean if s - reach <= t < lead or behind and stop < t <= e + reach]
        left = sum(1 for t in fit if t < s)
        if left < TRIAL_FILL * ahead or len(fit) - left < TRIAL_FILL * behind:
            continue
        r = read_block(y, {"s": s, "e": e}, (lead, stop), fit, reach, wd0, conf, 1.0, normal)
        if r["why"]:
            continue
        seen.append({k: abs(r[k]["eff"]) / r[k]["base"] if r[k]["base"] > 0 else 0.0 for k in ("sale", "dip", "net")})
        false += abs(r["net"]["eff"]) > r["net"]["half"]
    out = {"n": len(seen), "need": MIN_TRIALS if behind >= MIN_CLEAN_BEFORE else MIN_TRIALS_FORWARD}
    out["ok"] = out["n"] >= out["need"]
    if out["ok"]:
        out["false"] = false / len(seen)
        for k in ("sale", "dip", "net"):
            out[k] = sorted(x[k] for x in seen)[math.ceil(TRIAL_LEVEL * len(seen)) - 1]
    return out


def net_bar(r, trial):
    """The size a net must pass, as a share of baseline, to be more than what this baseline shows by itself."""
    return trial["net"] * (FORWARD_TIMES if r["behind"] < MIN_CLEAN_BEFORE else 1.0)


def doubt(r, trial, key):
    """Why a verdict cannot be told from what the baseline produces when nothing happened, or an empty string."""
    reads = f"it reads \"{VERDICTS[key]}\", but "
    if not trial["ok"]:
        return (reads + f"only {trial['n']} trial windows fit on the sale-free days (it needs {trial['need']}), too few to show how "
                "far this baseline goes wrong when nothing happened. A season could look the same. More full-price days, best over "
                "a year of them, would help")
    helps = (". Demand that is seasonal or turning does this. Over a year of history, or a sale placed away from the turn, "
             "would help")
    if r["behind"] < MIN_CLEAN_BEFORE and trial["false"] > 1 - TRIAL_LEVEL:
        return (reads + f"the baseline does not fit this file well: it also found an effect in {pct(trial['false'], 0)} of "
                f"{trial['n']} trial windows where nothing happened" + helps)
    for k, word in {"added": (("sale", "lift"), ("net", "net")), "moved": (("sale", "lift"), ("dip", "dip")),
                    "lost": (("net", "net"),)}[key]:
        size, bar = abs(r[k]["eff"]) / r[k]["base"], net_bar(r, trial) if k == "net" else trial[k]
        if size <= bar:
            return (reads + f"the baseline does not fit this file well enough: its {word} is {pct(size)} of baseline, and on days "
                    f"when nothing happened this baseline shows up to {pct(trial[k])}"
                    + (f" (twice that is asked for here, because it is carried forward)" if bar > trial[k] else "") + helps)
    return ""


def judge(r):
    """Return (verdict key, reason)."""
    if r["why"]:
        return "cannot", r["why"]
    if r["after"]["n"] < MIN_AFTER:
        return "cannot", f"only {r['after']['n']} days can be read after it, so the dip is unseen (needs {MIN_AFTER})"
    net, sale, dip = r["net"], r["sale"], r["dip"]
    lifted = sale["eff"] - sale["half"] > 0
    dipped = dip["eff"] + dip["half"] < 0
    if net["eff"] + net["half"] < 0:
        return "lost", ""
    if net["eff"] - net["half"] > 0:
        if not lifted:
            return "cannot", ("revenue ran above the baseline around it, but not clearly during the sale itself, so "
                              "something else may have caused it")
        if dip["eff"] > sale["eff"]:
            return "cannot", ("most of the gain came on days outside the sale, so something else may have caused it")
        return "added", ""
    if lifted and dipped and -dip["eff"] >= HALF_BACK * sale["eff"]:
        return "moved", ""
    if not lifted:
        return "cannot", "no clear lift even during the sale"
    return "cannot", "it lifted sales while it ran, but the days around it are too noisy to say if that was given back"


def given_back(r):
    """Share of the lift lost again on the days around the sale, for every sale with a lift to share out."""
    s, d = r["sale"], r["dip"]
    if s["eff"] - s["half"] <= 0:
        return "no clear lift"
    return pct(-d["eff"] / s["eff"], 0) if d["eff"] < 0 else "none"


def signed(x, cur):
    return ("+" if x > 0 else "") + money(x, cur)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    p.add_argument("daily", help="CSV of new-purchase revenue (or new paid subscriptions) by day")
    p.add_argument("sales", help="CSV of sale windows")
    p.add_argument("--after", default="28", help="days after a sale counted as its dip (default 28, minimum 14)")
    p.add_argument("--before", default="7", help="days before a sale counted as buyers waiting (default 7)")
    p.add_argument("--reach", default="84", help="how many days either side the baseline is drawn from (default 84)")
    p.add_argument("--merge-gap", default="7", help="sales fewer than this many days apart are read as one (default 7)")
    p.add_argument("--since", help="read the files only from this day on, YYYY-MM-DD, for example the first day after a long "
                   "run of sales (default: the first day in the daily file)")
    p.add_argument("--currency", help="code printed before money, for example EUR (default none)")
    a = p.parse_args()
    cur = check_currency(a.currency) if a.currency is not None else ""
    after, before = parse_whole(a.after, "--after", MIN_AFTER), parse_whole(a.before, "--before")
    reach, gap = parse_whole(a.reach, "--reach", MIN_CLEAN), parse_whole(a.merge_gap, "--merge-gap", 1)
    since = parse_date(a.since, "--since") if a.since is not None else None
    first, y, ign1 = read_daily(a.daily)
    last = first + datetime.timedelta(days=len(y) - 1)
    if since:
        if not first <= since <= last:
            fail(f"--since is {since}, outside the daily file, which runs from {first} to {last}.")
        y, first = y[(since - first).days:], since
        if not any(y):
            fail(f"Every amount from {since} on is 0, so there is nothing to read.")
    listed, ign2 = read_sales(a.sales, first)
    n, wd0 = len(y), first.weekday()
    # sales over before --since are not judged, but the days after them still are not normal days
    earlier = [x for x in listed if since and x["e"] < 0]
    sales = [x for x in listed if x not in earlier]
    for x in sales:
        if x["e"] < 0 or x["s"] > n - 1:
            fail(f"The sale '{x['name']}' ({x['start']} to {x['end']}) lies outside the daily file, which runs from {first} "
                 f"to {last}. Add those days or take the sale out of the list.")
    if not sales:
        fail(f"Every sale in {a.sales} ended before {since}, so --since leaves nothing to read.")
    partly = [x for x in sales if x["s"] < 0 or x["e"] > n - 1]

    print("# Sale readout\n")
    print(f"{'Days read' if since else 'Daily file'}: {n} days, {first} to {last}. Sales read: {len(sales)}.")
    if earlier:
        print(f"Left out because they ended before --since: {join_labels([x['name'] for x in earlier])}. The "
              f"{after} days after each are still kept out of the baseline.")
    if partly:
        print(f"Only partly inside those days: {join_labels([x['name'] for x in partly])}. A sale like that gets no verdict; "
              "its days in the file are kept out of the baseline and counted in the share of days on sale.")
    if ign1 or ign2:
        print(f"Columns not used: {', '.join(ign1 + ign2)}.")
    print()

    blocks = merge(sales, gap)
    from_day = max(0, n - 365)
    span = n - from_day
    on = {t for x in sales for t in range(max(from_day, x["s"]), min(n - 1, x["e"]) + 1)}
    share_days = len(on) / span
    total = sum(y[from_day:])
    share_money = sum(y[t] for t in on) / total if total else 0.0
    too_often = share_days > MAX_SALE_SHARE

    def assess(aft, bef, rch, slack=1.0, only=None):
        off = max(bef, before), max(aft, after)
        wins, clean = windows(blocks, n, bef, aft, *off)
        stale = {t for x in earlier for t in range(x["s"] - off[0], x["e"] + off[1] + 1)}
        clean = [t for t in clean if t not in stale]
        conf = 1 - 0.05 / len(blocks)
        return [read_block(y, b, w, clean, rch, wd0, conf, slack) if only is None or i in only else None
                for i, (b, w) in enumerate(zip(blocks, wins))]

    small = n < MIN_DAYS
    results = assess(after, before, reach)
    verdicts = [judge(r) for r in results]
    # the counting windows are our choice, so a verdict must survive a 10% move in each
    step = lambda v: max(1, math.ceil(v * CLOSE_FLIP))
    for aft, bef, rch, dr, lab in (
            (max(MIN_AFTER, after - step(after)), before, reach, 1.0, "days counted after it"),
            (after + step(after), before, reach, 1.0, "days counted after it"),
            (after, max(0, before - step(before)), reach, 1.0, "days counted before it"),
            (after, before + step(before), reach, 1.0, "days counted before it"),
            (after, before, max(MIN_CLEAN, reach - step(reach)), 1.0, "reach of the baseline"),
            (after, before, reach + step(reach), 1.0, "reach of the baseline"),
            (after, before, reach, (1 - CLOSE_FLIP), "allowance for growth changing pace"),
            (after, before, reach, (1 + CLOSE_FLIP), "allowance for growth changing pace")):
        settled = {i for i, v in enumerate(verdicts) if v[0] != "cannot"}
        for i, r in enumerate(assess(aft, bef, rch, dr, settled)):
            k = judge(r)[0] if i in settled else "cannot"
            if i in settled and k != verdicts[i][0]:
                verdicts[i] = ("cannot", f"it reads \"{VERDICTS[verdicts[i][0]]}\", but a 10% change in the {lab} "
                                         "changes that")
    trials = [None] * len(blocks)
    if not small and not too_often:
        wins, clean = windows(blocks, n, before, after, before, after)
        clean = [t for t in clean if not any(x["s"] - before <= t <= x["e"] + after for x in earlier)]
        for i, r in enumerate(results):
            if r["why"]:
                continue
            trials[i] = trial_windows(y, blocks[i], wins[i], clean, reach, wd0, 1 - 0.05 / len(blocks))
            if verdicts[i][0] != "cannot":
                why = doubt(r, trials[i], verdicts[i][0])
                verdicts[i] = ("cannot", why) if why else verdicts[i]
    if too_often:
        verdicts = [("cannot", "the product is on sale too often to know what a normal day looks like")] * len(blocks)

    if small:
        print("## Overall: too small to read\n")
        print(f"{n} days is below the {MIN_DAYS} this needs. Bring six months or more, with at least 28 sale-free days "
              "around each sale.\n")
        verdicts = [("cannot", "the daily file is too short")] * len(blocks)
    elif too_often:
        print(f"## Overall: {OVERALL_TOO_OFTEN}\n")
        free = first + datetime.timedelta(days=min(n, max(x["e"] for x in sales) + 1))
        print(f"The product was on sale on {pct(share_days, 0)} of days, over the one-third line. To get a sale that can be "
              "read: hold full price for sixteen weeks, run one sale, then hold full price for eight weeks "
              "more. Eight, because the first four count as the dip after the sale, and only the weeks after those show what a "
              "normal day looks like by then; with four, even a sale that worked usually reads \"cannot tell\". Then run this "
              "again on both full files, adding --since with the first full-price day, so that the crowded months are left "
              "out.")
        gaps = [(p, q) for p, q in zip(blocks, blocks[1:]) if q["s"] - p["e"] - 1 >= 112]
        if gaps:
            d = first + datetime.timedelta(days=gaps[-1][0]["e"] + 1)
            print(f"This file already holds {gaps[-1][1]['s'] - gaps[-1][0]['e'] - 1} full-price days before "
                  f"{gaps[-1][1]['names'][0]}, so --since {d} may be enough now.")
        else:
            print(f"If no sale follows the last one listed here, that day is {free}.")
        print()
    else:
        c = {k: sum(1 for v in verdicts if v[0] == k) for k in VERDICTS}
        print(f"## Overall: {c['added']} added revenue, {c['moved']} mostly moved it, "
              + (f"{c['lost']} lost revenue, " if c["lost"] else "") + f"{c['cannot']} cannot be told\n")

    print("## Verdict per sale\n")
    print("| Sale | Days | Verdict | Why |")
    print("|---|---|---|---|")
    for b, r, (k, why) in zip(blocks, results, verdicts):
        if k == "added":
            why = f"net {signed(r['net']['eff'], cur)}, and the whole interval is above zero"
        elif k == "lost":
            why = f"net {signed(r['net']['eff'], cur)}, and the whole interval is below zero"
            if r["sale"]["eff"] - r["sale"]["half"] > 0:
                why += ": the days around it lost more than the sale brought in"
            else:
                why += ". There was no clear lift during the sale either, so look for another cause in those weeks"
        elif k == "moved":
            why = (f"{pct(-r['dip']['eff'] / r['sale']['eff'], 0)} of the lift was given back around the sale, and what "
                   "is left cannot be told from zero")
        print(f"| {' + '.join(b['names'])} | {b['e'] - b['s'] + 1} | {VERDICTS[k]} | {why[:1].upper() + why[1:]} |")
    print()
    if any(len(b["names"]) > 1 for b in blocks):
        print(f"Sales joined with a plus sign overlap or sit fewer than {gap} days apart, so their effects cannot be "
              "separated. They are read as one campaign.\n")

    shown = [(b, r, q) for b, r, q in zip(blocks, results, trials) if not r["why"]]
    if shown and not too_often and not small:
        level = pct(1 - 0.05 / len(blocks), 1)
        print("## The numbers\n")
        print("| Sale | Lift while it ran | Before the sale | After the sale | Given back | Net added | "
              "Interval for net | Smallest net it could detect |")
        print("|---|---|---|---|---|---|---|---|")
        for b, r, q in shown:
            s, w, d, t = r["sale"], r["before"], r["after"], r["net"]
            least = max(t["half"], net_bar(r, q) * t["base"] if q["ok"] else 0.0)
            print(f"| {' + '.join(b['names'])} | {signed(s['eff'], cur)} ({s['eff'] / s['base'] * 100:+.0f}%) | "
                  f"{signed(w['eff'], cur)} over {w['n']} days | {signed(d['eff'], cur)} over {d['n']} days | "
                  f"{given_back(r)} | {signed(t['eff'], cur)} | {signed(t['eff'] - t['half'], cur)} to {signed(t['eff'] + t['half'], cur)} | "
                  + (f"{money(least, cur)} ({pct(least / t['base'], 0)} of baseline) |" if q["ok"] else "not known |"))
        print(f"\nEach figure is actual minus baseline. Intervals are at {level}, so that all {len(blocks)} together "
              "hold at 95%, and are widened where good and bad days come in runs. \"Given back\" is the loss on the days "
              "before and after as a share of the lift.\n")
        print("The baseline is also tried on windows shaped like each sale, placed on days no sale touches, where the right answer "
              "is zero. The size 95% of them stay within, as a share of baseline: "
              + "; ".join(f"{' + '.join(b['names'])} " + (f"lift {pct(q['sale'])}, net {pct(q['net'])} ({q['n']} windows)" if q["ok"]
                          else f"not known ({q['n']} windows, {q['need']} needed)") for b, r, q in shown)
              + ". A sale has to stand outside that before it gets a verdict. The windows overlap, so they are fewer separate "
              "tests than their number suggests. The smallest net counts both this and the interval.\n")
        print("The baseline follows growth. The rate it uses around each sale: "
              + "; ".join(f"{' + '.join(b['names'])} {r['growth'] * 100:+.1f}% a week" for b, r, _ in shown) + ".")
        alone = [" + ".join(b["names"]) for b, r, _ in shown if r["behind"] < MIN_CLEAN_BEFORE]
        if alone:
            print(f"For {join_labels(alone)} there are fewer than {MIN_CLEAN_BEFORE} sale-free days after the days counted, so "
                  "the baseline there is carried forward from earlier growth. The interval is wider for that. Rerun when "
                  "more full-price weeks have passed.")
        print()
        print("## How the net changes with the days counted afterwards\n")
        opts = sorted({14, after, after * 2})
        print("| Sale | " + " | ".join(f"{k} days" for k in opts) + " |")
        print("|---|" + "---|" * len(opts))
        grid = {k: assess(k, before, reach) for k in opts}
        for i, b in enumerate(blocks):
            if results[i]["why"]:
                continue
            cells = []
            for k in opts:
                g = grid[k][i]
                cells.append("no baseline left" if g["why"] else
                             signed(g["net"]["eff"], cur) + (f" ({g['after']['n']} seen)" if g["after"]["n"] < k else ""))
            print(f"| {' + '.join(b['names'])} | " + " | ".join(cells) + " |")
        print("\nThe days counted are a choice, not a measurement. If the net keeps falling as more days are counted, "
              "buyers were still using up what they bought in the sale.\n")

    print("## Is the list price still the price?\n")
    print(f"- On sale {len(on)} of {'the ' + str(span) + ' days read' if since else 'the last ' + str(span) + ' days'} "
          f"({pct(share_days)}).")
    print(f"- Those days brought {pct(share_money)} of the amount.")
    if share_money > 0.5 or too_often:
        print("- **The list price is no longer the price.** Most money comes in, or a third of days pass, at a discount. "
              "A \"was\" price few people pay is hard to defend.")
    else:
        print("- Most money still comes in at list price.")
    print()

    print("## Deadlines\n")
    print("| Sale | Discount | Ended when promised? | Deeper sale within "
          f"{DEEPER_WITHIN} days of the end? |")
    print("|---|---|---|---|")
    bad = 0
    for x in sales:
        later = [z for z in sales if z["discount"] > x["discount"] and z is not x
                 and x["s"] < z["s"] and z["s"] - x["e"] <= DEEPER_WITHIN]
        bad += (not x["kept"]) or bool(later)
        deeper = "; ".join(f"yes: {z['name']} at {pct(z['discount'], 0)}, "
                           + (f"{z['s'] - x['e']} days later" if z["s"] > x["e"] else "before it ended")
                           for z in later) or "no"
        print(f"| {x['name']} | {pct(x['discount'], 0)} | {'yes' if x['kept'] else '**no, extended**'} | {deeper} |")
    print()
    if bad:
        print(f"{bad} of {len(sales)} sales had a deadline that did not hold as the best price. Buyers learn from that to "
              "wait.\n")

    print("## What this does not show\n")
    print("- Profit. Net added is revenue or orders, not margin, and it leaves out the cost of the sale.")
    print("- Annual plans sold in the sale. Their cash arrives at once, while the monthly payments they replace would "
          f"have come over a year, far past the {after} days counted here. Read those by value per month as well.")
    print("- A sharp change in growth, or a season turning, at the same time. The baseline carries steady growth through the sale and allows for a "
          "gradual change of pace. Growth that jumped, stalled or turned with the season in those weeks is counted as the sale. "
          "The trial windows catch this only if the file has turned like that before. The risk is greatest for a sale near the "
          "end of the file.")
    print("- Anything else that happened that week. A launch or a press story in the window is counted as the sale.")
    print(f"- Certainty at the limits. One third of days on sale, {MIN_CLEAN} sale-free days around a sale with "
          f"{MIN_CLEAN_BEFORE} of them before it, half the lift given back, and the bar set by the trial windows (95% of them, "
          f"twice that for a net whose baseline is carried forward) are our rules of thumb.")
    print("- Whether sale buyers stay. Compare their renewal rate with full-price buyers from the same months.")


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
