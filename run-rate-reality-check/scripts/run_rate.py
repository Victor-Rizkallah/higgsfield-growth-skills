#!/usr/bin/env python3
"""What is the run rate, under which definition, and what is inside the window? Standard library only (Python 3.8+).

Input: a CSV of revenue by day.

    date,type,amount
    2026-11-01,subscription,912.40
    2026-11-01,usage,310.00
    2026-11-01,refund,25.00

  date    YYYY-MM-DD
  amount  revenue earned that day, 0 or more. Spread annual prepayments over their term first
  type    optional: subscription, usage, one_off or refund. Refunds are positive amounts and are
          subtracted. Without this column the recurring share and one-off sales cannot be shown
  collected   optional: cash received that day, 0 if none. It is used only to find the last day that has
          really happened, never as revenue

One row per date (or per date and type). Write 0 for a day with no revenue: a day with no row is
treated as missing. Leave out days that have not happened yet, or give --as-of: a yearly plan spread
over its term runs into the future, and those rows are not revenue yet.

    python run_rate.py revenue.csv --currency USD --company "Example Co"
    python run_rate.py revenue.csv --sale 2026-11-09:2026-11-15 --price-change 2026-12-01
"""
import argparse
import contextlib
import csv
import datetime as dt
import io
import math
import os
import re
import sys
from statistics import median

V_AGREE = "definitions agree: any is fair to quote with its name"
V_DIFFER = "definitions disagree: quote the definition with the number"
V_SPIKE = "the window holds a spike: the run rate overstates"
V_RISE = "the last weeks are raised: a spike and a new level look the same so far"
V_LOW = "the window is pulled low: the run rate understates"
V_GAPS = "days are missing from the window: no figure until they are filled in"
V_SHORT = "too short to read"

TYPES = ("subscription", "usage", "one_off", "refund")
MONTH = "Last full calendar month x 12"
WINDOW = 28              # days in the four-week window
MIN_WEEKS = 10           # weeks of history before a spike can be told from ordinary variation
FIT_WEEKS = 13           # weeks before the window used to set the trend
MIN_FIT = 6              # ordinary weeks needed among them
MIN_LEVEL_DAYS = 7       # ordinary days after a price change before the new level is read
FULL_LEVEL = 27          # days a rise must have lasted to be read as the level now
SPIKE_LIFT = 0.15        # a week must stand at least this far above trend (or the same step below it)
SPIKE_SIGMA = 4.0        # and this many standard deviations from it
MATERIAL = 0.05          # share of window revenue a spike or a shortfall must reach to change the verdict
MOSTLY = 0.5             # above this share of one-off or above-trend revenue there is no run rate to publish
COARSE = 0.25            # when no rise smaller than this could be flagged, the report says so at the top
REFUND_DAY = 0.10        # share of the unusual refunds a day must hold to be named
SCHEDULE_WARN = 3        # this many last days that only repeat or step down get a warning: they may lie in the future
SCHEDULE_STOP = 5        # and this many are refused until --as-of is given
SCHEDULE_SMALL = 0.25    # a step down counts here when it is under this share of the file's usual day-to-day change, or
                         # when the file never went this long without a rise before (weekends make real takings fall too)
SCHEDULE_DAYS = 7        # this many days are refused even when a few of them do not repeat
SCHEDULE_FALL = 8        # and so are this many falls in a row, whatever the file did before
SCHEDULE_SAME = 0.75     # share of day-to-day steps that must repeat the amount exactly
CASH_LAG = 31            # days --as-of may run past the last day with cash collected

# ---------------------------------------------------------------- refusals and parsing

def fail(msg):
    print(msg, file=sys.stderr)
    sys.exit(2)


def _plain_error(self, message):
    # argparse would print a usage block; one sentence is enough.
    msg = str(message).strip()
    msg = msg[:1].upper() + msg[1:]
    if not msg.endswith("."):
        msg += "."
    fail(msg + " Run with --help to see the options.")


argparse.ArgumentParser.error = _plain_error

NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)


def parse_number(text, name, allow_zero=True):
    s = str(text).strip()
    if s == "":
        fail(f"{name} is blank; a number is needed (write 0 if it is zero).")
    if s.lstrip("+-").lower() in ("nan", "inf", "infinity"):
        fail(f"{name} is '{s}'; it must be a finite number.")
    if "," in s:
        fail(f"{name} is '{s}'. Use a full stop for decimals and no thousands separators (1.5, 12000).")
    if not NUMBER.fullmatch(s):
        fail(f"{name} is '{s}', which is not a plain number (no currency signs, spaces or letters).")
    x = float(s)
    if math.isinf(x) or abs(x) > 1e15:
        fail(f"{name} is '{s}', which is too large to be a real value.")
    if x < 0:
        fail(f"{name} is {s}; it cannot be negative.")
    if x == 0 and not allow_zero:
        fail(f"{name} is 0; it must be above zero.")
    return x


def parse_rate(text, name):
    s = str(text).strip()
    pct_sign = s.endswith("%")
    x = parse_number(s[:-1] if pct_sign else s, name)
    if pct_sign:
        x /= 100.0
    elif x >= 1:
        fail(f"{name} is {s}, which is ambiguous. Give a rate as a fraction (0.35) or with a percent sign (35%).")
    if x >= 1:
        fail(f"{name} is {s}; it must be below 100%.")
    return x


def check_currency(text):
    if text is None:
        return ""
    s = str(text).strip()
    if not s:
        fail("--currency is empty; give it a value or leave the flag out.")
    if not re.fullmatch(r"[A-Za-z]{2,5}", s):
        fail(f"--currency is '{s}'; give a letter code such as EUR.")
    return s.upper()


def parse_whole(text, name, low, high):
    x = parse_number(text, name)
    if x != int(x) or not low <= x <= high:
        fail(f"{name} is {str(text).strip()}; it must be a whole number from {low} to {high}.")
    return int(x)


def load_csv(path, required, optional):
    """Return (header, [(line number, {column: text})], [columns not used])."""
    if os.path.isdir(path):
        fail(f"{path} is a folder, not a CSV file.")
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            raw = f.read()
    except FileNotFoundError:
        fail(f"File not found: {path}.")
    except UnicodeDecodeError:
        fail(f"{path} is not UTF-8 text. Save it as a UTF-8 CSV.")
    except (OSError, ValueError) as e:
        fail(f"Cannot read {path}: {getattr(e, 'strerror', None) or e}.")
    if "\x00" in raw:
        fail(f"{path} contains NUL bytes, so it is not a plain CSV. Save it as a UTF-8 CSV.")
    if not raw.strip():
        fail(f"{path} is empty. Expected a header row with: {', '.join(required)}.")
    rows = []
    try:
        reader = csv.reader(io.StringIO(raw), strict=True)
        for r in reader:
            if any(c.strip() for c in r):
                rows.append((reader.line_num, r))
    except csv.Error as e:
        fail(f"{path} is not a well-formed CSV ({e}). Check for an unclosed quote mark.")
    if not rows:
        fail(f"{path} holds only separators and no values. Expected a header row with: {', '.join(required)}.")
    header = [h.strip().lower() for h in rows[0][1]]
    if len(header) == 1:
        for sep, word in ((";", "semicolon"), ("\t", "tab"), ("|", "pipe")):
            if sep in header[0]:
                fail(f"{path} looks {word}-delimited. Save it as a comma-separated CSV with full stops for decimals.")
    seen = set()
    for h in header:
        if h and h in seen:
            fail(f"Column '{h}' appears twice in the header of {path}.")
        seen.add(h)
    for c in required:
        if c not in header:
            fail(f"{path} has no column '{c}'. Found: {', '.join(h or '(blank)' for h in header)}.")
    out = []
    for line, r in rows[1:]:
        if len(r) != len(header):
            hint = " A decimal comma such as 1,5 splits one value into two cells." if len(r) > len(header) else ""
            fail(f"Row {line} of {path} has {len(r)} cells; the header has {len(header)}.{hint}")
        out.append((line, {h: c.strip() for h, c in zip(header, r)}))
    if not out:
        fail(f"{path} has a header but no data rows.")
    unused = [h or "(blank)" for h in header if h not in required and h not in optional]
    return header, out, unused


def money(x, cur):
    sign = "-" if x < 0 else ""
    a = abs(x)
    body = f"{a:,.2f}" if a < 1000 else f"{a:,.0f}"
    return f"{sign}{cur + ' ' if cur else ''}{body}"


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


# ---------------------------------------------------------------- data

DAY = dt.timedelta(days=1)


def parse_date(text, name):
    s = text.strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s, re.ASCII):
        fail(f"{name} is '{s}'; every date must be written YYYY-MM-DD, such as 2026-11-05.")
    if not 1990 <= int(s[:4]) <= 2100:
        fail(f"{name} is '{s}'; check the year.")
    try:
        return dt.date(int(s[:4]), int(s[5:7]), int(s[8:]))
    except ValueError:
        fail(f"{name} is '{s}', which is not a real date.")


def read_revenue(path):
    header, raw, unused = load_csv(path, ["date", "amount"], ["type", "collected"])
    has_type = "type" in header
    days, seen, cash = {}, {}, {}
    for line, r in raw:
        d = parse_date(r["date"], f"Row {line} date")
        s = r["amount"]
        if s.startswith("-"):
            fail(f"Row {line} amount is {s}; amounts cannot be negative. Enter refunds as positive amounts with type refund.")
        x = parse_number(s, f"Row {line} amount")
        t = r["type"].lower() if has_type else "all"
        if has_type and t not in TYPES:
            fail(f"Row {line} type is '{r['type']}'; it must be one of: {', '.join(TYPES)}.")
        if (d, t) in seen:
            fail(f"Rows {seen[(d, t)]} and {line} both hold {d}" + (f" {t}" if has_type else "")
                 + "; add them up into one row per day" + (" and type." if has_type else "."))
        seen[(d, t)] = line
        days.setdefault(d, {})[t] = x
        if "collected" in header:
            c = r["collected"]
            cash[d] = cash.get(d, 0.0) + (parse_number(c, f"Row {line} collected") if c else 0.0)
    if "collected" in header and not any(cash.values()):
        fail(f"The collected column of {path} holds no cash at all, so it cannot show which days have happened. Fill it in "
             "or remove it.")
    return days, has_type, unused, max((d for d, c in cash.items() if c > 0), default=None)


def schedule_start(days, end):
    """(first day, days, firm) of a closing stretch that looks like plans spread over days still to come, or
    (None, 0, False). firm is False when the only sign is a run of ordinary-sized falls longer than any before it,
    which real takings produce by chance now and then, so that case is warned about and never refused.

    Real takings go up and down. Plans already sold and spread over their terms repeat the same amount, and can only
    step down as terms run out. So the signs are amounts that repeat or slip a little, up to the last day, and a
    stretch without a rise that is long, or longer than any this file had before."""
    steps, sizes, d = [], [], end
    while d in days and d - DAY in days:
        a, b = net(days[d]), net(days[d - DAY])
        steps.append((d - DAY, a > 0 and abs(a - b) < 0.005, a > 0 and a - b < 0.005))
        sizes.append(b - a)
        d -= DAY
    found = []
    same = 0
    if steps and steps[0][1]:
        for k, (day, equal, _) in enumerate(steps, 1):
            same += equal
            if k >= SCHEDULE_DAYS and same / k < SCHEDULE_SAME:
                break
            if k >= SCHEDULE_DAYS and equal:
                found.append(day)
    level = 0
    while level < len(steps) and steps[level][2]:
        level += 1
    if level >= SCHEDULE_FALL:
        found.append(steps[level - 1][0])
    usual = median(abs(x) for x in sizes) if sizes else 0.0
    quiet = 0
    while quiet < level and sizes[quiet] < max(0.005, SCHEDULE_SMALL * usual):
        quiet += 1
    if quiet + 1 >= SCHEDULE_WARN:
        found.append(end - quiet * DAY)
    longest = run = 0
    for _, _, no_rise in steps[level:]:
        run = run + 1 if no_rise else 0
        longest = max(longest, run)
    firm = bool(found)
    if level >= SCHEDULE_WARN and level > longest and len(steps) >= WINDOW:
        found.append(end - (level - 1) * DAY)
    begins = min(found) if found else None
    return (begins, (end - begins).days + 1, firm) if begins else (None, 0, False)


def net(day):
    return sum(v for t, v in day.items() if t != "refund") - day.get("refund", 0.0)


def unusual_refunds(days, w0, base):
    """{day: refund beyond the usual rate} for the window, or {} when they come to less than a material share of it.

    The usual rate is the median over the four-week blocks before the window, so refunds booked once a month count as
    usual and one large refund long ago does not."""
    def sums(a):
        ds = [a + k * DAY for k in range(WINDOW) if a + k * DAY in days]
        back = sum(days[d].get("refund", 0.0) for d in ds)
        return ds, back, sum(regular(days[d]) for d in ds) + back
    rates = [back / gross for ds, back, gross in (sums(w0 - k * WINDOW * DAY) for k in (1, 2, 3)) if len(ds) == WINDOW and gross > 0]
    usual = median(rates) if rates else 0.0
    ds, back, gross = sums(w0)
    total = back - usual * gross
    if total < MATERIAL * base:
        return {}
    over = {d: days[d].get("refund", 0.0) - usual * (regular(days[d]) + days[d].get("refund", 0.0)) for d in ds}
    over = {d: x for d, x in over.items() if x >= REFUND_DAY * total}
    return over if sum(over.values()) >= MATERIAL * base else {}


def regular(day):
    """Net revenue without one-off sales: the part a trend can be fitted to."""
    return net(day) - day.get("one_off", 0.0)


class Series:
    def __init__(self, days, first, end):
        self.days, self.first, self.end = days, first, end

    def missing(self, a, b):
        return sum(1 for k in range((b - a).days + 1) if a + k * DAY not in self.days)

    def total(self, a, b, f=net):
        s, d = 0.0, a
        while d <= b:
            if d in self.days:
                s += f(self.days[d])
            d += DAY
        return s


# ---------------------------------------------------------------- spikes

class Trend:
    """Robust log-linear trend through the ordinary weeks BEFORE the four-week window, carried into it.

    The window never sets the line it is judged against. Weeks holding a declared sale, a missing day or a price
    change are left out of the fit. A declared price change moves the level, not the slope: each side of it is read
    on its own. Week 0 is the most recent."""

    def __init__(self, series, sales, changes):
        self.S, self.ok = series, False
        end, self.w0 = series.end, series.end - (WINDOW - 1) * DAY
        self.cuts = sorted({p for p in changes if series.first < p <= end})
        self.sale_days = {x + k * DAY for x, y in sales for k in range((min(y, end) - x).days + 1)}
        self.unread = []         # price changes too recent for the new level to be read
        weeks = []
        for i in range(WINDOW // 7, WINDOW // 7 + FIT_WEEKS):
            b = end - i * 7 * DAY
            a = b - 6 * DAY
            if a < series.first:
                break
            t = series.total(a, b, regular)
            if t > 0 and not series.missing(a, b) and self.seg(a) == self.seg(b) and not any(
                    a + k * DAY in self.sale_days for k in range(7)):
                weeks.append((i, a, math.log(t), self.seg(a)))
        slopes = [(q[2] - p[2]) / (q[0] - p[0]) for k, p in enumerate(weeks) for q in weeks[k + 1:] if p[3] == q[3]]
        if len(weeks) < MIN_FIT or len(slopes) < MIN_FIT:
            return
        self.m = median(slopes)
        by = {}
        for i, _, y, s in weeks:
            by.setdefault(s, []).append(y - self.m * i)
        # a side with one or two weeks is too thin to set its level, unless no side has more
        self.level = {s: median(v) for s, v in by.items() if len(v) >= 3}
        used = [w for w in weeks if w[3] in self.level]
        n = len(used)
        if n < MIN_FIT - 2:
            return
        res = [abs(y - self.m * i - self.level[s]) for i, _, y, s in used]
        # the larger of two spread estimates: the median one alone runs low on a dozen weeks and raises false spikes
        self.sigma = max(0.02, 1.4826 * median(res), 1.2533 * sum(res) / n) * math.sqrt(n / (n - 1.0 - len(self.level)))
        self.n, self.mid = n, sum(w[0] for w in used) / n
        self.sxx = sum((w[0] - self.mid) ** 2 for w in used)
        fac = {}
        for i, a, _, s in used:
            for k in range(7):
                d = a + k * DAY
                fac.setdefault(d.weekday(), []).append(regular(series.days[d]) / math.exp(self.m * i + self.level[s]))
        fw = {w: max(0.0, median(v)) for w, v in fac.items()}
        tot = sum(fw.values())
        self.fw = {w: v / tot for w, v in fw.items()} if tot > 0 else {w: 1 / 7.0 for w in range(7)}
        # a side of a price change with too little history before the window is read from its own days
        for s in range(max(self.level) + 1, len(self.cuts) + 1):
            a = self.cuts[s - 1]
            b = self.cuts[s] - DAY if s < len(self.cuts) else end
            old = self.level[max(self.level)]
            ds = [a + k * DAY for k in range((b - a).days + 1)]
            ds = [d for d in ds if d in series.days and d not in self.sale_days and self.at(d, old) > 0]
            r = median(regular(series.days[d]) / self.at(d, old) for d in ds) if len(ds) >= MIN_LEVEL_DAYS else 0.0
            if r > 0:
                self.level[s] = old + math.log(r)
            else:
                self.unread.append(a)
                self.level[s] = old
        self.ok = True

    def seg(self, d):
        return sum(p <= d for p in self.cuts)

    def at(self, d, level):
        return math.exp(self.m * ((self.S.end - d).days // 7) + level) * self.fw[d.weekday()]

    def expected(self, d):
        s = self.seg(d)
        return self.at(d, self.level[s] if s in self.level else self.level[min(self.level, key=lambda x: abs(x - s))])

    def ratio(self, ds):
        e = sum(self.expected(d) for d in ds)
        return sum(regular(self.S.days[d]) for d in ds) / e if e > 0 else 1.0

    def cut(self, i, n_days):
        """How far week i must stand from the line, in logs. A few days vary more than a full week, and the line's own
        error grows as it is carried forward."""
        return max(math.log(1 + SPIKE_LIFT) * math.sqrt(7.0 / n_days),
                   SPIKE_SIGMA * self.sigma * math.sqrt(7.0 / n_days + 1.0 / self.n + (i - self.mid) ** 2 / self.sxx))

    def week(self, i):
        """The days of week i that have a row and no declared sale."""
        a = self.S.end - (i * 7 + 6) * DAY
        return [a + k * DAY for k in range(7) if a + k * DAY in self.S.days and a + k * DAY not in self.sale_days]

    def odd_weeks(self):
        """{week: +1 or -1} for window weeks off the line, judged on their undeclared days; None = nothing to judge."""
        out = {}
        for i in range(WINDOW // 7):
            ds = self.week(i)
            if not ds:
                out[i] = None
                continue
            r = self.ratio(ds)
            y = math.log(r) if r > 0 else -math.inf
            out[i] = 1 if y > self.cut(i, len(ds)) else -1 if y < -self.cut(i, len(ds)) else 0
        return out

    def since(self, odd, side):
        """First day of a rise (side 1) or fall (side -1) that still holds on the last day, or None."""
        i, last = 0, None
        while i in odd and (odd[i] in (side, None) or side * (self.ratio(self.week(i)) - 1) > 0.1):
            last = i if odd[i] == side else last      # a week just short of the line does not end the run
            i += 1
        if last is None:
            return None
        tail = [self.S.end - k * DAY for k in range(3)]
        tail = [d for d in tail if d in self.S.days and d not in self.sale_days]
        if not tail:
            return None
        # one large refund is not a fall, so the typical day counts there; a rise is read on the total
        r = self.ratio(tail) if side > 0 else median(self.ratio([d]) for d in tail)
        if (r <= 1 + SPIKE_LIFT) if side > 0 else (r >= 1 / (1 + SPIKE_LIFT)):
            return None
        # the start is the day that best splits the window into "on the line" and "at one other level"
        a = max(self.w0, self.S.end - (last * 7 + 6 + 3) * DAY)
        ds = [a + k * DAY for k in range((self.S.end - a).days + 1)]
        ds = [(d, self.ratio([d])) for d in ds if d in self.S.days and d not in self.sale_days]
        best = None
        for k in range(max(1, len(ds) - 2)):
            after = [r for _, r in ds[k:]]
            mean = sum(after) / len(after)
            err = sum((r - 1) ** 2 for _, r in ds[:k]) + sum((r - mean) ** 2 for r in after)
            if best is None or err < best[0]:
                best = (err, ds[k][0])
        return best[1]

    def days_off(self, i, side):
        """The stretch of days that puts week i off the line."""
        ds = self.week(i)
        off = [d for d in ds if (self.ratio([d]) > 1.25 if side > 0 else self.ratio([d]) < 0.75)] or ds
        return [d for d in ds if any(a <= d <= b for a, b in stretches(off))]

    def gap(self, ds):
        """Revenue above the line on these days (below it when negative)."""
        return sum(regular(self.S.days[d]) - self.expected(d) for d in ds)


def stretches(ds):
    """Group days into stretches; a gap of one or two days does not split a stretch."""
    out = []
    for d in sorted(set(ds)):
        if out and (d - out[-1][1]).days <= 3:
            out[-1][1] = d
        else:
            out.append([d, d])
    return [(a, b) for a, b in out]


def join(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def span(ds):
    return join([f"{a}" if a == b else f"{a} to {b}" for a, b in stretches(ds)])


# ---------------------------------------------------------------- report

def main():
    ap = argparse.ArgumentParser(description="Run rate under each common definition, and what sits inside the window.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__,
                                 allow_abbrev=False)
    ap.add_argument("revenue", help="CSV: date, amount, and optionally type")
    ap.add_argument("--as-of", help="last day of the window, YYYY-MM-DD; it must be a day that has happened (default: the "
                    "last day with cash if there is a collected column, else the last date in the file)")
    ap.add_argument("--sale", action="append", default=[], metavar="START:END",
                    help="a known sale, YYYY-MM-DD:YYYY-MM-DD; repeat for more than one")
    ap.add_argument("--price-change", action="append", default=[], metavar="DATE",
                    help="first day of new prices, YYYY-MM-DD; repeat for more than one. It is read as a new level, "
                    "not as a spike")
    ap.add_argument("--tolerance", default="0.10", help="spread between definitions that still counts as agreement "
                    "(default 0.10)")
    ap.add_argument("--company", default="The company", help="name to put in the statement")
    ap.add_argument("--currency", help="letter code printed before money, e.g. EUR (default none)")
    a = ap.parse_args()
    cur = check_currency(a.currency)
    tol = parse_rate(a.tolerance, "--tolerance")
    if tol == 0:
        fail("--tolerance is 0; no two definitions ever match exactly. Use something like 0.10.")
    who = " ".join(a.company.split())
    if not who:
        fail("--company is empty; give it a value or leave the flag out.")
    sales = []
    for s in a.sale:
        bits = s.split(":")
        if len(bits) != 2:
            fail(f"--sale is '{s}'; write it as START:END, such as 2026-11-09:2026-11-15.")
        x, y = parse_date(bits[0], "--sale start"), parse_date(bits[1], "--sale end")
        if y < x:
            fail(f"--sale {s} ends before it starts.")
        sales.append((x, y))
    changes = sorted({parse_date(s, "--price-change") for s in a.price_change})
    days, has_type, unused, last_cash = read_revenue(a.revenue)
    first, last = min(days), max(days)
    for p in changes:
        if not first < p <= last:
            fail(f"--price-change is {p}, but it must fall inside the file, after {first} and no later than {last}.")
    notes = []
    if a.as_of is not None:
        end = parse_date(a.as_of, "--as-of")
        if not first <= end <= last:
            fail(f"--as-of is {end}, outside the file, which runs from {first} to {last}.")
        if last_cash and (end - last_cash).days > CASH_LAG:
            fail(f"--as-of is {end}, but the last cash in the file came in on {last_cash}; revenue after that has not "
                 "happened yet, so use a date near it.")
        begins, _, _ = schedule_start(days, end)
        if last_cash and end > last_cash:
            notes.append(f"The last cash in the file came in on {last_cash}, {(end - last_cash).days} day(s) before the last day "
                         f"of the window. The figures hold only if {end} has already happened and revenue was really earned "
                         "up to it.")
        if begins:
            notes.append(f"The amounts only repeat or step down from {begins} to {end}. That is what plans already sold look like "
                         f"once spread over days still to come. The figures hold only if {end} has already happened.")
    elif last_cash:
        end = last_cash
        if last > end:
            notes.append(f"The file runs on to {last}, but the last cash came in on {end}, so the window stops there. Later rows "
                         "are plans spread over days that have not happened.")
    else:
        end = last
        begins, n_days, firm = schedule_start(days, end)
        if firm and n_days >= SCHEDULE_STOP:
            fail(f"The amounts only repeat or step down from {begins} to {end}, which is what prepaid plans look like when they "
                 "are spread over days still to come; give --as-of with the last day that has really happened.")
        if begins:
            notes.append(f"The amounts only repeat or step down in the last {n_days} days, from {begins} to {end}. Real takings "
                         "seldom do that; plans already sold and spread over days still to come do. If any of those days has not "
                         "happened yet, run this again with --as-of and the last day that has.")
    days = {d: v for d, v in days.items() if d <= end}
    S = Series(days, first, end)
    span_days = (end - first).days + 1
    weeks = span_days // 7

    if span_days < WINDOW:
        print("# Run rate check\n")
        print(f"## Verdict: {V_SHORT}\n")
        print(f"The file covers {span_days} day(s) up to {end}. A four-week figure needs {WINDOW} days, and telling a spike "
              f"from ordinary variation needs {MIN_WEEKS * 7}. No run rate is given.")
        return
    w0 = end - (WINDOW - 1) * DAY
    base = S.total(w0, end)
    if base <= 0:
        fail(f"Net revenue from {w0} to {end} is {base:g}, so there is no run rate to state.")

    # definitions
    defs = [("Last 4 weeks x 13", f"{w0} to {end}", base * 13)]
    me = end if (end + DAY).day == 1 else end.replace(day=1) - DAY
    ms = me.replace(day=1)
    raw_month = None         # shown, but left out of the spread: a month's length is not a change in the business
    if ms < first:
        defs.append((MONTH, "no full month in the file", None))
    elif S.missing(ms, me):
        defs.append((MONTH, f"{S.missing(ms, me)} day(s) of {ms} to {me} have no row", None))
    else:
        raw_month = S.total(ms, me) * 12
        defs.append((MONTH, f"{ms} to {me}", raw_month))
        defs.append((f"The same month, corrected for its {me.day} days", f"{ms} to {me}", raw_month * (365 / 12) / me.day))
    defs.append(("Last week x 52", f"{end - 6 * DAY} to {end}", S.total(end - 6 * DAY, end) * 52))
    y0 = end - 364 * DAY
    gaps = S.missing(max(y0, first), end)
    ttm = S.total(y0, end) if y0 >= first and not gaps else None
    defs.append(("Last 12 months as earned", f"{y0} to {end}" if ttm is not None else
                 f"needs 365 days, the file has {span_days}" if y0 < first else f"{gaps} day(s) have no row", ttm))
    mix = {}
    d = w0
    while d <= end:
        for t, v in days.get(d, {}).items():
            mix[t] = mix.get(t, 0.0) + v
        d += DAY
    gross = sum(v for t, v in mix.items() if t != "refund")
    sub_share = mix.get("subscription", 0.0) / gross if has_type else None
    if has_type:
        defs.append(("Recurring only: subscriptions, last 4 weeks x 13", f"{w0} to {end}", base * sub_share * 13))
    else:
        defs.append(("Recurring only", "needs a type column", None))
    ranked = [(v, n) for n, _, v in defs if v is not None and n != MONTH]
    vals = [v for v, _ in ranked]
    spread = (max(vals) - min(vals)) / (base * 13)

    # what is inside the window
    one_off = mix.get("one_off", 0.0)
    # a large refund is known from the data, so the weeks are compared with the trend without it
    refund_days = unusual_refunds(days, w0, base)
    refund_out = sum(refund_days.values())
    T = Trend(Series({d: dict(v, refund=v["refund"] - refund_days[d]) if d in refund_days else v for d, v in days.items()},
                     first, end), sales, changes)
    fit = T.ok
    in_sales = [(max(x, w0), min(y, end)) for x, y in sales if x <= end and y >= w0]
    declared = {x + k * DAY for x, y in in_sales for k in range((y - x).days + 1)}
    gone = [w0 + k * DAY for k in range(WINDOW) if w0 + k * DAY not in days]
    note_sale, lifted, lowered, risen, fallen, new_level = [], [], [], None, None, None
    sale_excess = other_excess = dip = 0.0
    if fit:
        odd = T.odd_weeks()
        risen, fallen = T.since(odd, 1), T.since(odd, -1)
        if risen and (end - risen).days + 1 >= FULL_LEVEL:
            new_level, risen = risen, None      # it fills the window, so it is the level now
        plain = [w0 + k * DAY for k in range(WINDOW) if w0 + k * DAY in days and w0 + k * DAY not in declared]
        up, down = set(), set()
        if risen:
            up.update(d for d in plain if d >= risen)
        for i, side in odd.items():
            if side == 1 and not new_level:
                up.update(d for d in T.days_off(i, 1) if not risen or d < risen and i * 7 > (end - risen).days)
            if side == -1 and not fallen:
                down.update(T.days_off(i, -1))
        lifted, lowered = sorted(up), sorted(down)
        other_excess, dip = max(0.0, T.gap(lifted)), max(0.0, -T.gap(lowered))
        # on a new level a sale is measured from that level, not from the old line
        lift = T.ratio(plain) if new_level and plain else 1.0
        counted = set()
        for x, y in in_sales:
            ds = [x + k * DAY for k in range((y - x).days + 1) if x + k * DAY in days]
            e = sum(regular(T.S.days[d]) - lift * T.expected(d) for d in ds)
            note_sale.append((x, y, e))
            if e > 0:
                counted.update(ds)
        sale_excess = max(0.0, sum(regular(T.S.days[d]) - lift * T.expected(d) for d in counted))
        left_in = [d for d in plain if d not in up and d not in down]
    shortfall = dip + refund_out
    excess = sale_excess + other_excess
    odd_total = excess + one_off
    odd_share = odd_total / base
    low_share = shortfall / base
    net_share = odd_share - low_share        # the verdict goes by what is left after the two are set against each other
    clean = (base - odd_total) * 13
    filled = clean + shortfall * 13
    refunded = sum(T.S.days[d].get("refund", 0.0) for d in lowered)
    low_parts = []
    if refund_out:
        low_parts.append(f"refunds took {money(refund_out, cur)} more than usual on {span(refund_days)}")
    if dip:
        low_parts.append(f"revenue was {money(dip, cur)} below trend on {span(lowered)}"
                         + (f", when refunds came to {money(refunded, cur)}" if refunded >= 0.5 * dip else ""))
    low_words = join(low_parts) if low_parts else ""
    # the window against the four weeks before it, always shown: no test can catch a rise that the noise hides
    p0 = w0 - WINDOW * DAY
    prev = S.total(p0, w0 - DAY) if p0 >= first and not S.missing(p0, w0 - DAY) else 0.0
    move = base / prev - 1 if prev > 0 and not gone else None
    against = ("" if move is None else "level with" if abs(move) < 0.005 else
               f"up {pct(move, 0)} on" if move > 0 else f"down {pct(-move, 0)} on")
    up1 = [math.exp(T.cut(i, 7)) - 1 for i in range(WINDOW // 7)] if fit else []
    if fit and min(up1) > COARSE:
        notes.append(f"Days vary so much in this file that a rise of less than about {pct(min(up1), 0)} inside the window would not "
                     "be flagged" + (f". The window is {against} the four weeks before" if against else "")
                     + "; ask what changed before you publish.")

    reason = []
    if gone or weeks < MIN_WEEKS or fit is None:
        verdict = V_GAPS if gone else V_SHORT
        if gone:
            reason.append(f"{len(gone)} of the {WINDOW} days in the window have no row ({span(gone)}). A missing day is not a "
                          "day without revenue, so the figures below are too low by whatever it brought in. Export those days "
                          "again, or add rows with 0 if nothing was sold.")
        elif weeks < MIN_WEEKS:
            reason.append(f"The file covers {span_days} days up to {end}. The definitions are worked out below, but telling a "
                          f"sale week from ordinary variation needs {MIN_WEEKS * 7} days, so nobody can say yet whether "
                          "the window is typical.")
        else:
            reason.append(f"Too few ordinary weeks are left before the window to set a trend: {MIN_FIT} of the {FIT_WEEKS} weeks "
                          "before it are needed (weeks with no revenue, with missing days, with a declared sale or with a "
                          "price change do not count). So the window cannot be checked for a spike.")
        if one_off > 0:
            reason.append(f"One-off sales of {money(one_off, cur)} are already in the window and add "
                          f"{money(one_off * 13, cur)} to the four-week figure.")
    elif risen and odd_share >= MATERIAL:
        verdict = V_RISE
        settle = risen + (WINDOW - 1) * DAY
        reason.append(f"Revenue has stood above its earlier trend since {risen}, up to the last day in the file. That is "
                      f"{(end - risen).days + 1} days, too few to say whether it is a spike or a new level. Run this again "
                      f"with data to {settle}, when a full four weeks have passed since the rise. If it is a new level, the "
                      "four-week figure will then hold it on its own.")
        reason.append(f"Until then the pace lies between {money(clean, cur)}, with the {money(odd_total, cur)} above trend "
                      f"or one-off left out, and {money(base * 13, cur)}, with it counted.")
    elif -net_share >= MATERIAL or refund_out and low_share > odd_share:
        verdict = V_LOW
        reason.append(f"{low_words[0].upper() + low_words[1:]}. That is {pct(low_share)} of the "
                      f"{money(base, cur)} in the window. Times 13 it takes {money(shortfall * 13, cur)} off the run rate. If it "
                      f"was a one-off, four ordinary weeks would not lose it again: without it the figure is {money(filled, cur)}"
                      + (", with one-off and above-trend revenue left out too." if odd_total > 0 else "."))
        if -net_share < MATERIAL * 1.1:
            reason.append(f"That is close to the {pct(MATERIAL, 0)} line used here, so treat it as a warning, not a finding.")
    elif net_share >= MATERIAL:
        verdict = V_SPIKE
        reason.append(f"{money(odd_total, cur)} of the {money(base, cur)} in the window ({pct(odd_share)}) is above trend or "
                      f"one-off. Times 13 it puts {money(odd_total * 13, cur)} into the run rate that four ordinary weeks "
                      "would not.")
        if net_share < MATERIAL * 1.1:
            reason.append(f"That is close to the {pct(MATERIAL, 0)} line used here, so treat it as a warning, not a finding.")
    elif spread <= tol * 0.9:
        verdict = V_AGREE
        reason.append(f"The highest and lowest differ by {pct(spread)} of the four-week figure, inside the {pct(tol, 0)} "
                      "allowed.")
    else:
        verdict = V_DIFFER
        reason.append(f"The highest and lowest differ by {pct(spread)} of the four-week figure; {pct(tol, 0)} is allowed.")
        if spread <= tol * 1.1:
            reason.append("That is too close to the line to call agreement, so the cautious reading is given.")
    if verdict in (V_AGREE, V_DIFFER) and max(odd_share, low_share) >= MATERIAL:
        reason.append(f"The window holds {money(odd_total, cur)} above trend or one-off and {money(shortfall, cur)} the other way"
                      + (f" ({low_words})" if low_words else "") + ". They "
                      "roughly cancel, so the figure is close to an ordinary four weeks, but say so if you are asked.")
    if new_level and verdict not in (V_GAPS, V_SHORT):
        reason.append("All four weeks stand well above the weeks before them. That is read here as growth; if a sale ran for "
                      "the whole window, declare it with --sale.")
    if verdict in (V_RISE, V_SPIKE) and shortfall > 0:
        reason.append(f"The window also holds {money(shortfall, cur)} that pulls the other way: {low_words}.")
    if fallen and verdict != V_GAPS:
        reason.append(f"Revenue has stood below the line its earlier weeks point to since {fallen}, up to the last day: growth has "
                      "slowed or sales have dropped. Nothing is added back for that"
                      + (", and the four-week figure still counts the better days before it." if (end - fallen).days + 1 < FULL_LEVEL
                         else "."))

    print("# Run rate check\n")
    for x in notes:
        print(f"**Check first:** {x}\n")
    if gone:
        print(f"**Missing days:** {len(gone)} of the {WINDOW} days in the window have no row: {span(gone)}.\n")
    print(f"Window: {w0} to {end}. Revenue is net of refunds"
          + (f", in {cur}." if cur else ".")
          + (f" It is {against} the four weeks before ({money(prev, cur)}, {p0} to {w0 - DAY})." if against else
             " It cannot be compared with the four weeks before: the file does not hold them in full.") + "\n")
    print(f"## Verdict: {verdict}\n")
    print(" ".join(reason) + "\n")

    print("## The same business under each definition\n")
    print("| Definition | Days used | Figure | Against 4 weeks x 13 |")
    print("|---|---|---|---|")
    for name, used, v in defs:
        if v is None:
            print(f"| {name} | {used} | not available | |")
        else:
            print(f"| {name} | {used} | {money(v, cur)} | {(v / (base * 13) - 1) * 100:+.1f}% |")
    if raw_month is not None:
        print(f"\nMonths have 28 to 31 days, which alone moves a month times 12 by up to 8%. The spread below uses the "
              "corrected month, so the calendar does not count as a disagreement.")
    print(f"\nSpread, highest minus lowest: {money(max(vals) - min(vals), cur)}, or {pct(spread)} of the four-week figure."
          + (" The 12-month figure is money earned; the others are a pace.\n" if ttm is not None else
             f" Earned since the file begins on {first}: {money(S.total(first, end), cur)}.\n"))

    print("## What is inside the four weeks\n")
    print("| Step | In the window | Times 13 |")
    print("|---|---|---|")
    print(f"| Revenue as recorded | {money(base, cur)} | {money(base * 13, cur)} |")
    if fit:
        def less(label, x):
            print(f"| {label} | {money(-x, cur) if x else money(0, cur)} | {money(-x * 13, cur) if x else money(0, cur)} |")
        if sale_excess:
            less("Less revenue above trend on the days of a declared sale", sale_excess)
        if other_excess or not sale_excess:
            less(f"Less revenue above trend{', days ' + span(lifted) if lifted else ''}", other_excess)
    else:
        print("| Less revenue above trend | not checked | not checked |")
    if has_type:
        print(f"| Less one-off sales | {money(-one_off, cur) if one_off else money(0, cur)} | "
              f"{money(-one_off * 13, cur) if one_off else money(0, cur)} |")
    else:
        print("| Less one-off sales | not known: no type column | |")
    print(f"| What is left | {money(base - odd_total, cur)} | {money(clean, cur)} |")
    if refund_out:
        print(f"| Refunds beyond the usual, days {span(refund_days)} | {money(refund_out, cur)} | {money(refund_out * 13, cur)} |")
    if dip:
        print(f"| Shortfall against trend, days {span(lowered)} | {money(dip, cur)} | {money(dip * 13, cur)} |")
    if shortfall:
        print(f"| What is left, with the shortfall made up | {money(base - odd_total + shortfall, cur)} | {money(filled, cur)} |")
    print(f"\nThe multiplier works on everything in the window: each extra {money(100, cur)} taken in these four weeks adds "
          f"{money(1300, cur)} to the run rate, whether or not it ever comes again.\n")
    for x, y, e in note_sale:
        print(f"- Declared sale {x} to {y}: " + (f"{money(e, cur)} above trend." if e > 0 else
              "no revenue above trend is visible in those days."))
    for x, y in sales:
        if not (x <= end and y >= w0):
            print(f"- Declared sale {x} to {y} lies outside the window and does not touch the four-week figure.")
    if sale_excess and left_in:
        rest = T.gap(left_in)
        print(f"- The other {len(left_in)} days of the window stand {money(abs(rest), cur)} {'above' if rest >= 0 else 'below'} trend in "
              "all. That is not put down to the sale and stays in the figure.")
    for p in changes:
        if p > end or p <= w0:
            print(f"- Price change on {p}: " + ("after the window, so it does not touch the four-week figure." if p > end else
                  "the whole window is at the new prices."))
        elif fit and p in T.unread:
            print(f"- Price change on {p}: fewer than {MIN_LEVEL_DAYS} ordinary days have passed since, too few to read the new "
                  "level, so those days are still judged against the old one.")
        elif fit:
            s = T.seg(p)
            was = T.level[max(x for x in T.level if x < s)]
            old, new = (sum(T.at(w0 + k * DAY, v) for k in range(WINDOW)) * 13 for v in (was, T.level[s]))
            print(f"- Price change on {p}: read as a new level, not a spike. On the trend, four weeks times 13 is about "
                  f"{money(old, cur)} at the level before it and {money(new, cur)} at the level since ({(new / old - 1) * 100:+.1f}%). "
                  "The recorded figure mixes the two. The new level is read from the days since the change, so another lasting "
                  "rise in those days would be counted as part of it.")
    if lowered or refund_days:
        print(f"- Find out what happened on {span(list(lowered) + list(refund_days))} before saying it was a one-off.")
    if lifted:
        print(f"- No sale was declared for {span(lifted)}. Find out what happened then before publishing. If prices went up, "
              "declare the first day with --price-change.")
    if note_sale or lifted or lowered or refund_days or changes or any(not (x <= end and y >= w0) for x, y in sales):
        print()

    print("The four-week figure at earlier dates:\n")
    print("| Four weeks ending | Last 4 weeks x 13 |")
    print("|---|---|")
    for back in (0, 7, 14, 21, 28, 56, 84):
        e = end - back * DAY
        if e - (WINDOW - 1) * DAY >= first:
            hole = S.missing(e - (WINDOW - 1) * DAY, e)
            print(f"| {e} | {money(S.total(e - (WINDOW - 1) * DAY, e) * 13, cur)}"
                  + (f" ({hole} day(s) missing)" if hole else "") + " |")
    print()

    if has_type:
        print("## What recurs\n")
        print("| Type | In the window | Share of gross |")
        print("|---|---|---|")
        for t in TYPES[:3]:
            print(f"| {t} | {money(mix.get(t, 0.0), cur)} | {pct(mix.get(t, 0.0) / gross)} |")
        rf = mix.get("refund", 0.0)
        print(f"| refund | {money(-rf, cur) if rf else money(0, cur)} | {pct(rf / gross)} |")
        print("\nRefunds are taken off each type in proportion. Only the subscription part belongs in a figure called "
              "recurring; usage can stop next month without anyone cancelling.\n")

    print("## Statement you can publish\n")
    refunds = mix.get("refund", 0.0)
    blocked = None
    if verdict in (V_SHORT, V_GAPS):
        blocked = "None yet: " + ("days are missing from the window." if gone else
                                  "there is too little ordinary history to call this window typical.")
    elif clean <= 0:
        blocked = ("None. With one-off sales and revenue above trend taken out, less than nothing is left in the window. "
                   + (f"Refunds of {money(refunds, cur)} are larger than the ordinary revenue. If they pay back a one-off "
                      "sale, take them off that sale's row and run this again." if refunds > 0 else
                      "These four weeks do not show an ordinary pace."))
    elif odd_share > MOSTLY:
        blocked = (f"None. {pct(odd_share)} of the window is one-off or above trend, so most of the figure would be money that "
                   "may never come again. Four ordinary weeks are needed first.")
    elif shortfall > MOSTLY * (base - odd_total + shortfall):
        blocked = ("None. More than half of the revenue four ordinary weeks would bring is missing from this window, so neither "
                   "figure stands for the business. Four ordinary weeks are needed first.")
    if blocked:
        print(blocked + "\n")
        if gone:
            print("Fill in the missing days first. Until then even the revenue earned in these weeks is not known.\n")
        else:
            since = w0 if verdict not in (V_SHORT, V_GAPS) else first
            earned = S.total(since, end)
            single = sum(v.get("one_off", 0.0) for d, v in days.items() if d >= since)
            holes = S.missing(since, end)
            print("What you can say instead, without multiplying anything:\n")
            print(f"> {who} earned {money(earned, cur)} from {since} to {end}, net of refunds"
                  + (f" and including {money(single, cur)} of one-off sales" if single > 0 else "")
                  + (f". {holes} day(s) in that time have no record" if holes else "")
                  + (f". That is {against} the four weeks before" if against and since == w0 else "")
                  + ". This figure is unaudited.\n")
    else:
        bits, out = [], []
        if verdict in (V_SPIKE, V_RISE):
            if sale_excess > 0:
                out.append(f"{money(sale_excess, cur)} above our normal trend on the days of our sale of "
                           + join([f"{x} to {y}" for x, y, e in note_sale if e > 0]))
            if other_excess > 0:
                out.append(f"{money(other_excess, cur)} above our normal trend ({span(lifted)})")
            if one_off > 0:
                out.append(f"{money(one_off, cur)} of one-off sales")
        window = f"the four weeks from {w0} to {end}"
        if out:
            bits.append(f"{who}'s annualised revenue run rate was about {money(clean, cur)} at {end}: revenue for {window}, "
                        f"leaving out {join(out)}, multiplied by 13. With everything counted, those four weeks times 13 give "
                        f"{money(base * 13, cur)}.")
            if verdict == V_RISE:
                bits.append(f"Revenue has been higher since {risen}, and it is too early to say whether that will last.")
            bits.append("Both figures are net of refunds, and both are a pace, not revenue earned over a year.")
        else:
            bits.append(f"{who}'s annualised revenue run rate was {money(base * 13, cur)} at {end}: revenue for {window}, net of "
                        "refunds, multiplied by 13. It is a pace, not revenue earned over a year.")
        if against:
            bits.append(f"As recorded, revenue in these four weeks was {against} the four weeks before.")
        if verdict == V_LOW:
            bits.append(f"The figure understates an ordinary four weeks: {low_words}. With that made up" + (f" and {money(odd_total, cur)} of one-off or above-trend revenue left out"
                        if odd_total > 0 else "") + f", the same sum gives {money(filled, cur)}.")
        elif shortfall > 0 and (out or refund_out):
            bits.append(f"In the same weeks {low_words}, which is not made up here.")
        inside = [p for p in changes if w0 < p <= end]
        if inside:
            bits.append(f"The window includes a price change on {join([str(p) for p in inside])}, so "
                        f"{(end - max(inside)).days + 1} of its {WINDOW} days are at the current prices.")
        if fallen and (end - fallen).days + 1 < FULL_LEVEL:
            bits.append(f"Revenue has run below its earlier trend since {fallen}.")
        if has_type:
            bits.append(f"Subscriptions were {pct(sub_share, 0)} of all revenue in those weeks"
                        + ("; the rest was usage or one-off sales and may not repeat." if sub_share < 0.995 else "."))
        if ttm is not None:
            bits.append(f"Revenue earned in the 12 months to {end} was {money(ttm, cur)}.")
        bits.append("These figures are unaudited.")
        print("> " + " ".join(bits) + "\n")

    print("## What the verdict depends on\n")
    if fit:
        need = pct(min(up1), 0) + (f" to {pct(max(up1), 0)}" if pct(min(up1), 0) != pct(max(up1), 0) else "")
        print(f"- Trend: a line through {T.n} ordinary weeks before the window that ignores outliers, "
              f"{(math.exp(-T.m) - 1) * 100:+.1f}% a week here, carried into the window. The window plays no part in setting it. A "
              f"week counts as a spike when it is {need} or more above that line (set by how much ordinary weeks vary in this "
              f"file). So the smallest rise that could be flagged here is about {pct(min(up1), 0)}; a smaller sale would not show, "
              "and one near that size often would not either, so declare known sales with --sale.")
        print(f"- A spike or one-off changes the verdict from {pct(MATERIAL, 0)} of window revenue; here it is "
              f"{pct(odd_share)}." + (f" So does a shortfall; here it is {pct(low_share)}." if shortfall else ""))
        print(f"- A rise that still holds on the last day is read as the level now once it has lasted {FULL_LEVEL} of the "
              f"{WINDOW} days. Before that a spike and a new level cannot be told apart.")
    print(f"- Our own rules of thumb, not measured lines: the {pct(MATERIAL, 0)} of window revenue, the {pct(SPIKE_LIFT, 0)} least "
          f"height of a spike, the {FULL_LEVEL} days, the {pct(tol, 0)} between definitions, the {pct(COARSE, 0)} rise above which the noise is "
          f"pointed out, the {SCHEDULE_WARN} and {SCHEDULE_STOP} last days that look like the future, and no statement when over "
          f"{pct(MOSTLY, 0)} of the window is one-off or above trend.")
    lo_v, hi_v = min(ranked), max(ranked)
    print(f"- The choice of definition: highest is \"{hi_v[1]}\", lowest is \"{lo_v[1]}\".")
    all_missing = S.missing(first, end)
    if all_missing:
        print(f"- {all_missing} day(s) between {first} and {end} have no row ({len(gone)} inside the window). They are missing, "
              "not zero: weeks that hold one are left out of the trend, and definitions that need one are not given.")
    if unused:
        print(f"- Columns not used: {', '.join(unused)}.")
    print("\n## What this does not show\n")
    print("- Whether the last day has really happened. The script does not know today's date; it only looks for repeated "
          "amounts at the end of the file.")
    print("- Whether the amounts were earned or only collected. An annual prepayment booked on the day it was paid would "
          "inflate every line here.")
    print("- Churn, margin, or how much of the figure comes from a few customers.")
    print("- A lift that lasts the whole window or longer: it reads as growth. Declare long sales with --sale.")
    print("- An audit. It checks the arithmetic and the wording, not the books.")


def _run():
    # Hold the report back until it is complete, so a refusal prints one sentence and nothing else.
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            main()
    except SystemExit as e:
        if e.code in (0, None):
            sys.stdout.write(buf.getvalue())
        raise
    except Exception as e:
        fail(f"The script stopped on something it did not expect ({type(e).__name__}); no result was produced.")
    sys.stdout.write(buf.getvalue())


if __name__ == "__main__":
    _run()
