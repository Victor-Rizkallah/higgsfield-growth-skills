#!/usr/bin/env python3
"""How fast do you go live after a supplier ships, and do those launches bring sign-ups?
Standard library only (Python 3.8+).

    python launch_lag.py launches.csv signups.csv
    python launch_lag.py launches.csv              (days from release to live only)

LAUNCHES, one row per launch:

    name,released,live,packet
    Receipt API,2026-02-03,2026-02-04,yes

  released  date the supplier made it public (YYYY-MM-DD)
  live      date your customers could use it (YYYY-MM-DD)
  packet    optional, yes or no: did the full launch packet go out with it
  known_ahead  optional, yes or no: the released date is one announced in advance on which the change takes
               effect (a rule, a yearly version). With yes, live may be earlier and the lag then counts as 0

SIGN-UPS, optional, one row per calendar day with no gaps (a day with none is a 0):

    date,signups
    2026-01-01,118

METHOD
  Lift compares the sign-ups in the days after going live with the same weekdays in the weeks before,
  leaving out any day that sits in another launch's window. Steady growth is taken out first. Ordinary
  weeks (no launch) are then put through the same sum, and launches are compared with those, so growth
  and week-to-week noise are not read as lift. Launches whose windows overlap are read as one event: its
  lag is the shortest among the launches that went live on its first day, and it counts as a packet
  launch only if every launch in it had one. Each event also gets its own interval, for people who have
  too few launches to read together.
"""
import argparse
import contextlib
import csv
import datetime
import io
import math
import random
import re
import sys

LIFT_VERDICTS = ("launches lift sign-ups", "no lift visible", "too small to read")
# the minimums below are our rules of thumb
MIN_EVENTS = 5             # readable launch events needed before a lift verdict
MIN_ORDINARY = 4           # ordinary (no-launch) weeks needed to compare with
MIN_BASE_SIGNUPS = 20      # expected sign-ups in a window; below this one event says nothing
MIN_CLEAN_WEEKS = 2        # clean same-weekday days needed behind every day in a window
MIN_LAG_EVENTS = 8         # events needed before lag is compared with lift
MIN_PACKET_GROUP = 5       # events needed on each side of the packet comparison
PERMUTATIONS = 10000
SEED = 20261229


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

NUMBER = re.compile(r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$")


def parse_number(text, name):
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
        fail(f"{name} is '{s}', which is too large to be real.")
    if x < 0:
        fail(f"{name} is {s}; it cannot be negative.")
    return x


def parse_count(text, name):
    x = parse_number(text, name)
    if x != int(x):
        fail(f"{name} is {str(text).strip()}; it must be a whole number.")
    return int(x)


def parse_rate(text, name):
    s = str(text).strip()
    pct_sign = s.endswith("%")
    x = parse_number(s[:-1] if pct_sign else s, name)
    if pct_sign:
        x /= 100.0
    elif x > 1:
        fail(f"{name} is {s}. Give a rate as a fraction (0.35) or with a percent sign (35%), not as a bare {s}.")
    if x > 1:
        fail(f"{name} is {s}; a rate cannot exceed 100%.")
    return x


def load_csv(path, required, optional):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            raw = f.read()
    except FileNotFoundError:
        fail(f"File not found: {path}.")
    except IsADirectoryError:
        fail(f"{path} is a folder, not a CSV file.")
    except UnicodeDecodeError:
        fail(f"{path} is not UTF-8 text. Save it as a UTF-8 CSV.")
    except (OSError, ValueError) as e:
        fail(f"Cannot read {path}: {getattr(e, 'strerror', None) or e}.")
    if "\0" in raw:
        fail(f"{path} contains NUL bytes, so it is not plain text. Save it again as a UTF-8 CSV.")
    if not raw.strip():
        fail(f"{path} is empty. Expected a header row with: {', '.join(required)}.")
    try:
        rows = [(i, r) for i, r in enumerate(csv.reader(io.StringIO(raw)), start=1)]
    except csv.Error as e:
        fail(f"{path} is not a readable CSV file ({e}).")
    rows = [(i, r) for i, r in rows if any(c.strip() for c in r)]
    if not rows:
        fail(f"{path} holds only commas and blanks. Expected a header row with: {', '.join(required)}.")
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
            fail(f"{path} has no column '{c}'. Found: {', '.join(header)[:200]}.")
    for h in header:
        if h not in required and h not in optional:
            fail(f"{path} has a column this script does not use: '{h}'. Expected only: "
                 f"{', '.join(list(required) + list(optional))}.")
    out = []
    for i, r in rows[1:]:
        if len(r) != len(header):
            hint = " A decimal comma such as 1,5 splits one value into two cells." if len(r) > len(header) else ""
            fail(f"Row {i} of {path} has {len(r)} cells; the header has {len(header)}.{hint}")
        out.append((i, {h: c.strip() for h, c in zip(header, r)}))
    if not out:
        fail(f"{path} has a header but no data rows.")
    return header, out


def parse_label(text, name):
    s = " ".join(str(text).split())
    if not s:
        fail(f"{name} is blank.")
    return s


def cell(s):
    return s.replace("|", "/")


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def signed(x, d=1):
    return f"{x * 100:+.{d}f}%"


def parse_date(text, name):
    s = str(text).strip()
    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", s):
        fail(f"{name} is '{s}'. Write every date as YYYY-MM-DD, for example 2027-03-09; other formats are "
             "refused because day and month can be swapped.")
    try:
        d = datetime.date(int(s[:4]), int(s[5:7]), int(s[8:]))
    except ValueError:
        fail(f"{name} is '{s}', which is not a real date.")
    if not 1990 <= d.year <= 2100:
        fail(f"{name} is '{s}'; the year looks wrong.")
    return d


# ---------------------------------------------------------------- statistics

def betacf(a, b, x):
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                    -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-12:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * betacf(a, b, x) / a
    return 1.0 - front * betacf(b, a, 1 - x) / b


def t_crit(df, level=0.95):
    """Two-sided critical value of Student's t, by bisection."""
    lo, hi = 0.0, 1000.0
    for _ in range(100):
        mid = (lo + hi) / 2
        two_tail = betainc(df / 2.0, 0.5, df / (df + mid * mid))
        if two_tail > 1 - level:
            lo = mid
        else:
            hi = mid
    return hi


def mean(xs):
    return sum(xs) / len(xs)


def var(xs):
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def welch(xs, ys):
    """Difference of means with a 95% interval, unequal variances."""
    a, b = var(xs) / len(xs), var(ys) / len(ys)
    d = mean(xs) - mean(ys)
    if a + b <= 0:
        return d, d, d
    df = (a + b) ** 2 / (a * a / (len(xs) - 1) + b * b / (len(ys) - 1))
    h = t_crit(max(1.0, df)) * math.sqrt(a + b)
    return d, d - h, d + h


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2.0
        i = j + 1
    return out


def corr(a, b):
    ma, mb = mean(a), mean(b)
    sa = sum((x - ma) ** 2 for x in a)
    sb = sum((y - mb) ** 2 for y in b)
    if sa <= 0 or sb <= 0:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sa * sb)


# ---------------------------------------------------------------- input

def read_launches(path):
    header, rows = load_csv(path, ["name", "released", "live"], ["packet", "known_ahead"])
    out, names = [], {}
    for i, r in rows:
        name = parse_label(r["name"], f"Row {i} name")
        if name.lower() in names:
            fail(f"Launch '{name}' appears twice in {path} (rows {names[name.lower()]} and {i}).")
        names[name.lower()] = i
        rel = parse_date(r["released"], f"Row {i} released")
        live = parse_date(r["live"], f"Row {i} live")
        ahead = False
        if "known_ahead" in header:
            if r["known_ahead"].lower() not in ("yes", "no"):
                fail(f"Row {i}: known_ahead is '{r['known_ahead']}'; use yes or no.")
            ahead = r["known_ahead"].lower() == "yes"
        if live < rel and not ahead:
            fail(f"Row {i}: '{name}' went live on {live}, before the supplier released it on {rel}; check the dates, or add a "
                 "known_ahead column with yes if that is an effective date announced in advance.")
        if (rel - live).days > 366:
            fail(f"Row {i}: '{name}' went live more than a year before its effective date {rel}; check the dates.")
        packet = None
        if "packet" in header:
            p = r["packet"].lower()
            if p not in ("yes", "no"):
                fail(f"Row {i}: packet is '{r['packet']}'. Use yes or no.")
            packet = p == "yes"
        out.append({"name": name, "released": rel, "live": live, "packet": packet, "lag": max(0, (live - rel).days),
                    "early": max(0, (rel - live).days)})
    out.sort(key=lambda e: (e["live"], e["name"]))
    return out, "packet" in header


def read_signups(path):
    _, rows = load_csv(path, ["date", "signups"], [])
    data = {}
    for i, r in rows:
        d = parse_date(r["date"], f"Row {i} date")
        if d in data:
            fail(f"Date {d} appears twice in {path}. Give one total per day.")
        data[d] = parse_count(r["signups"], f"Row {i} signups")
    days = sorted(data)
    for a, b in zip(days, days[1:]):
        if (b - a).days != 1:
            fail(f"{path} has no row for {a + DAY}. Give every calendar day, with 0 for a day without sign-ups.")
    if sum(data.values()) == 0:
        fail(f"{path} has no sign-ups at all; there is nothing to compare.")
    return data


DAY = datetime.timedelta(days=1)


def parse_other(items):
    days = set()
    for t in items or []:
        parts = t.split(":")
        if len(parts) > 2:
            fail(f"--other is '{t}'. Give one date or start:end, for example 2026-11-27:2026-11-30.")
        a = parse_date(parts[0], "--other")
        b = parse_date(parts[-1], "--other")
        if b < a:
            fail(f"--other is '{t}'; the end is before the start.")
        if (b - a).days > 366:
            fail(f"--other is '{t}', longer than a year. Check the dates.")
        while a <= b:
            days.add(a)
            a += DAY
    return days


# ---------------------------------------------------------------- the reading

def make_events(launches, window):
    """Launches whose windows overlap become one event, dated from the first. Nothing here depends on names."""
    events = []
    for l in launches:
        if events and (l["live"] - events[-1]["items"][-1]["live"]).days < window:
            events[-1]["items"].append(l)
        else:
            events.append({"items": [l]})
    for e in events:
        e["start"] = e["items"][0]["live"]
        e["lag"] = min(l["lag"] for l in e["items"] if l["live"] == e["start"])
        e["packet"] = all(l["packet"] for l in e["items"])
    return events


def analyse(data, launches, window, weeks, other):
    events = make_events(launches, window)
    first, last = min(data), max(data)
    launch_days = set()
    for l in launches:
        for k in range(window):
            launch_days.add(l["live"] + k * DAY)
    clean = {d for d in data if d not in launch_days and d not in other}

    # steady growth per week: slope of log sign-ups on time over clean days, within weekday
    by_wd = {}
    for d in clean:
        by_wd.setdefault(d.weekday(), []).append(((d - first).days, math.log(data[d] + 0.5)))
    num = den = 0.0
    for pts in by_wd.values():
        mt, my = mean([p[0] for p in pts]), mean([p[1] for p in pts])
        num += sum((t - mt) * (y - my) for t, y in pts)
        den += sum((t - mt) ** 2 for t, y in pts)
    growth = 7 * num / den if den > 0 else 0.0

    def read(start):
        """(actual, expected) sign-ups over the window, or a reason it cannot be read."""
        actual = expected = 0.0
        for k in range(window):
            d = start + k * DAY
            if d < first or d > last:
                return "window falls outside the sign-up file"
            if d in other:
                return "another event (--other) falls in its window"
            base = [data[d - 7 * w * DAY] * math.exp(growth * w)
                    for w in range(1, weeks + 1) if d - 7 * w * DAY in clean]
            if len(base) < MIN_CLEAN_WEEKS:
                return "too few clean weeks before it"
            actual += data[d]
            expected += mean(base)
        if expected < MIN_BASE_SIGNUPS:
            return f"fewer than {MIN_BASE_SIGNUPS} sign-ups expected"
        if actual <= 0:
            return "no sign-ups in its window"
        return actual, expected

    ordinary = []
    d = first
    while d <= last:
        if all((d + k * DAY) in clean for k in range(window)):
            r = read(d)
            if not isinstance(r, str):
                ordinary.append(math.log(r[0] / r[1]))
                d += window * DAY
                continue
        d += DAY
    centre = mean(ordinary) if ordinary else 0.0
    for e in events:
        r = read(e["start"])
        if isinstance(r, str):
            e["why"], e["log"] = r, None
        else:
            e["why"], e["log"] = None, math.log(r[0] / r[1])
            e["expected"] = r[1] * math.exp(centre)
            e["lift"] = math.exp(e["log"] - centre) - 1
    good = [e for e in events if e["log"] is not None]
    res = {"events": events, "good": good, "ordinary": ordinary, "centre": centre, "growth": growth, "ci": None}
    for e in events:
        e["own"] = None
    if good and len(ordinary) >= MIN_ORDINARY:
        # where one more ordinary week would fall, at 95% shared across the events read
        n = len(ordinary)
        h = t_crit(n - 1, 1 - 0.05 / len(good)) * math.sqrt(var(ordinary) * (1 + 1.0 / n))
        for e in good:
            e["own"] = (math.exp(e["log"] - centre - h) - 1, math.exp(e["log"] - centre + h) - 1)
    if len(good) < MIN_EVENTS or len(ordinary) < MIN_ORDINARY:
        res["verdict"] = LIFT_VERDICTS[2]
        return res
    d, lo, hi = welch([e["log"] for e in good], ordinary)
    res["ci"] = (math.exp(d) - 1, math.exp(lo) - 1, math.exp(hi) - 1)
    res["verdict"] = LIFT_VERDICTS[0] if lo > 0 else LIFT_VERDICTS[1]
    return res


def pace(launches):
    """Launch days per year in the file, or None with fewer than two."""
    days = sorted({l["live"] for l in launches})
    span = (days[-1] - days[0]).days
    return (len(days) - 1) * 365.25 / span if span > 0 else None


def packet_lags(launches):
    ly = [l["lag"] for l in launches if l["packet"]]
    ln = [l["lag"] for l in launches if not l["packet"]]
    if ly and ln:
        print(f"Median lag in days: {median(ly):g} with the packet ({plural(len(ly), 'launch', 'launches')}), "
              f"{median(ln):g} without ({plural(len(ln), 'launch', 'launches')}).")
    return ly, ln


def lag_summary(launches, target):
    lags = [l["lag"] for l in launches]
    within = sum(1 for x in lags if x <= target)
    print("## Days from supplier release to live\n")
    print(f"Median {median(lags):g}, longest {max(lags)}. Live within {plural(target, 'day')}: {within} of {len(lags)}.\n")
    early = sum(1 for l in launches if l["early"])
    if early:
        print(f"{plural(early, 'launch', 'launches')} went live before an effective date known in advance (known_ahead is yes). "
              "The lag is counted as 0, and any lift is read from the day customers could use it.\n")


def lag_text(l):
    return f"0 ({plural(l['early'], 'day')} early)" if l["early"] else str(l["lag"])


def crowded(launches, data, window):
    """True when launch windows cover at least half the days in the sign-up file."""
    days = {l["live"] + k * DAY for l in launches for k in range(window)}
    return 2 * sum(1 for d in data if d in days) >= len(data)


def lag_only(launches, has_packet, target):
    print("# Supplier launch read-out\n")
    print(f"{plural(len(launches), 'launch', 'launches')}. No sign-ups file was given, so this is the lag table only: whether "
          "launches brought sign-ups was not read.\n")
    lag_summary(launches, target)
    print("| Launch | Released | Live | Days |" + (" Packet |" if has_packet else ""))
    print("|---|---|---|---|" + ("---|" if has_packet else ""))
    for l in launches:
        print(f"| {cell(l['name'])} | {l['released']} | {l['live']} | {lag_text(l)} |"
              + (f" {'yes' if l['packet'] else 'no'} |" if has_packet else ""))
    print()
    if has_packet and packet_lags(launches)[0]:
        print()
    print("## What this does not show\n")
    print("- Whether any launch brought sign-ups. Give each launch its own tagged link from now on, and start a file of "
          "sign-ups per calendar day.")
    print("- Why a launch was slow. Late access from the supplier and a slow build look the same here.")


def plural(n, one, many=None):
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False, description="Days from a supplier's release to your launch, and whether launches "
                                 "lift sign-ups.")
    ap.add_argument("launches", help="CSV with name, released, live and optionally packet and known_ahead (yes or no)")
    ap.add_argument("signups", nargs="?", help="CSV with date and signups, one row per calendar day; leave it out to get "
                    "the lag table only")
    ap.add_argument("--window", default="7", help="days counted after going live, 3 to 14 (default 7)")
    ap.add_argument("--baseline-weeks", default="4", help="weeks before the launch used as baseline, 2 to 12 (default 4)")
    ap.add_argument("--target-days", default="1", help="the lag you are aiming for, in days (default 1)")
    ap.add_argument("--other", action="append", metavar="START:END", help="dates when something else moved sign-ups "
                    "(a sale, press); kept out of baselines, and launches in them are not read. Repeatable")
    a = ap.parse_args()
    window = parse_count(a.window, "--window")
    if not 3 <= window <= 14:
        fail(f"--window is {window}; use 3 to 14 days.")
    weeks = parse_count(a.baseline_weeks, "--baseline-weeks")
    if not 2 <= weeks <= 12:
        fail(f"--baseline-weeks is {weeks}; use 2 to 12.")
    target = parse_count(a.target_days, "--target-days")
    launches, has_packet = read_launches(a.launches)
    other = parse_other(a.other)
    if a.signups is None:
        lag_only(launches, has_packet, target)
        return
    data = read_signups(a.signups)
    r = analyse(data, launches, window, weeks, other)
    good, ordinary = r["good"], r["ordinary"]

    print("# Supplier launch read-out\n")
    print(f"{plural(len(launches), 'launch', 'launches')}; sign-ups from {min(data)} to {max(data)} "
          f"({plural(len(data), 'day')}, {plural(sum(data.values()), 'sign-up')}).\n")
    print(f"## Verdict: {r['verdict']}\n")
    if r["ci"]:
        m, lo, hi = r["ci"]
        extra = mean([e["expected"] for e in good])
        print(f"Sign-ups in the {window} days after going live were {signed(m)} against baseline, 95% interval "
              f"{signed(lo)} to {signed(hi)}, from {plural(len(good), 'launch event')} compared with "
              f"{plural(len(ordinary), 'ordinary week')}. On an average expected {extra:,.0f} sign-ups that is "
              f"{extra * m:+,.0f} per launch ({extra * lo:+,.0f} to {extra * hi:+,.0f}).\n")
        if r["verdict"] == LIFT_VERDICTS[1]:
            if hi < 0:
                print("Sign-ups were lower after launches than in ordinary weeks. Look for what else happened then.\n")
            else:
                print(f"The interval includes zero. This does not prove launches do nothing: a lift of up to "
                      f"{signed(hi)} is still consistent with these data.\n")
    else:
        need = []
        if len(good) < MIN_EVENTS:
            need.append(f"{plural(len(good), 'launch event')} can be read and at least {MIN_EVENTS} are needed")
        if len(ordinary) < MIN_ORDINARY:
            need.append(f"{plural(len(ordinary), 'ordinary week')} without a launch can be read and at least "
                        f"{MIN_ORDINARY} are needed")
        print("Too small to read: " + "; ".join(need) + ". Use the lag table meanwhile."
              + (" Launches come so often that too few ordinary weeks remain, so sign-ups by day cannot separate them: tag each "
                 "launch's own links instead." if len(ordinary) < MIN_ORDINARY and crowded(launches, data, window) else "") + "\n")
        rate = pace(launches)
        if len(good) < MIN_EVENTS and rate and (MIN_EVENTS - len(good)) / rate > 1:
            print(f"At the pace in this file (about {rate:.1f} launch dates a year), {MIN_EVENTS} readable events are about "
                  f"{(MIN_EVENTS - len(good)) / rate:.1f} years away. Do not wait for them: read each launch on its own below, "
                  "and count the sign-ups that arrive through its own tagged link.\n")

    lag_summary(launches, target)
    where = {}
    for n, e in enumerate(r["events"], start=1):
        for l in e["items"]:
            where[l["name"]] = (n, e)
    print("| Launch | Released | Live | Days |" + (" Packet |" if has_packet else "") + f" Sign-ups against baseline, {window} days |")
    print("|---|---|---|---|" + ("---|" if has_packet else "") + "---|")
    for l in launches:
        n, e = where[l["name"]]
        txt = f"not read: {e['why']}" if e["why"] else signed(e["lift"])
        if e["own"]:
            txt += f", {signed(e['own'][0])} to {signed(e['own'][1])}"
        if len(e["items"]) > 1:
            txt += f" (event {n}, shared by {len(e['items'])} launches)"
        pk = f" {'yes' if l['packet'] else 'no'} |" if has_packet else ""
        print(f"| {cell(l['name'])} | {l['released']} | {l['live']} | {lag_text(l)} |{pk} {txt} |")
    print()
    if len(ordinary) >= 2:
        o = [math.exp(x - r["centre"]) - 1 for x in ordinary]
        print(f"Single launches are noisy. Ordinary weeks with no launch ran from {signed(min(o))} to {signed(max(o))} "
              f"by the same sum. Steady growth of {signed(math.exp(r['growth']) - 1)} a week was taken out first.\n")
    own = [e for e in good if e["own"]]
    if own:
        up = [e for e in own if e["own"][0] > 0]
        down = [e for e in own if e["own"][1] < 0]
        level = "95%" if len(own) == 1 else f"95% across the {len(own)} events read"
        print(f"The range after each figure is that launch on its own ({level}): how far one week can sit from an ordinary "
              f"one. {len(up)} of {len(own)} {'is' if len(up) == 1 else 'are'} above zero throughout"
              + (f", {len(down)} below" if down else "") + ". A range that includes zero cannot be told from an "
              "ordinary week; a range above zero says that week was better, not that launches in general are.\n")
    joint = [n for n, e in enumerate(r["events"], start=1) if len(e["items"]) > 1]
    if joint:
        print(f"Launches less than {window} days apart cannot be separated, so {'event' if len(joint) == 1 else 'events'} "
              f"{', '.join(str(n) for n in joint)} {'is' if len(joint) == 1 else 'are'} read once. The event's lag is the "
              "shortest among the launches that went live on its first day"
              + (", and it counts as a packet launch only if all of them had one" if has_packet else "") + ".\n")

    print("## Does a shorter lag go with a bigger lift?\n")
    glag = [e["lag"] for e in good]
    if len(good) < MIN_LAG_EVENTS or len(ordinary) < MIN_ORDINARY:
        print(f"Too small to read: {plural(len(good), 'readable launch event')}, and at least {MIN_LAG_EVENTS} are "
              f"needed, plus {MIN_ORDINARY} ordinary weeks to compare with.\n")
    elif len(set(glag)) < 3:
        print("Cannot be read: the lags hardly differ between launches.\n")
    else:
        ra, rb = ranks(glag), ranks([e["log"] for e in good])
        rho = corr(ra, rb)
        rng = random.Random(SEED)
        hits, sh = 0, rb[:]
        for _ in range(PERMUTATIONS):
            rng.shuffle(sh)
            if abs(corr(ra, sh)) >= abs(rho) - 1e-12:
                hits += 1
        p = (hits + 1) / (PERMUTATIONS + 1)
        ptxt = "p < 0.001" if p < 0.001 else f"p = {p:.3f}"
        if p < 0.05 and rho < 0:
            s = "Yes in these data: launches that went live sooner had the bigger lifts"
        elif p < 0.05:
            s = "The reverse in these data: launches that went live later had the bigger lifts"
        else:
            s = "No relation visible"
        print(f"{s} (rank correlation {rho:+.2f}, {ptxt}, {len(good)} events, {PERMUTATIONS:,} shuffles). This is a "
              "pattern, not proof: big releases may get both faster work and more attention.\n")

    if has_packet:
        print("## With and without the launch packet\n")
        ly, ln = packet_lags(launches)
        single = [e for e in good if len({l["packet"] for l in e["items"]}) == 1]
        gy = [e["log"] for e in single if e["packet"]]
        gn = [e["log"] for e in single if not e["packet"]]
        if len(gy) < MIN_PACKET_GROUP or len(gn) < MIN_PACKET_GROUP:
            print(f"Lift with against without: too small to read ({len(gy)} and {len(gn)} readable events; at least "
                  f"{MIN_PACKET_GROUP} of each are needed).\n")
        else:
            d, lo, hi = welch(gy, gn)
            print(f"Sign-ups after launches with the packet against launches without: {signed(math.exp(d) - 1)}, 95% "
                  f"interval {signed(math.exp(lo) - 1)} to {signed(math.exp(hi) - 1)}"
                  + (". The interval includes zero: no difference visible." if lo <= 0 <= hi else "."))
            if median(ly) < median(ln):
                print("Launches with the packet were also faster, so this cannot say which of the two mattered.")
            print()

    if r["ci"]:
        print("## Sensitivity to the settings\n")
        print("| Window | Baseline weeks | Lift | 95% interval | Reading |")
        print("|---|---|---|---|---|")
        variants = [(window, weeks), (max(3, window - 2), weeks), (min(14, window + 2), weeks),
                    (window, max(2, weeks - 1)), (window, min(12, weeks + 2))]
        same, total, seen = 0, 0, set()
        for w, b in variants:
            if (w, b) in seen:
                continue
            seen.add((w, b))
            v = analyse(data, launches, w, b, other) if (w, b) != (window, weeks) else r
            if v["ci"]:
                print(f"| {w} days | {b} | {signed(v['ci'][0])} | {signed(v['ci'][1])} to {signed(v['ci'][2])} | {v['verdict']} |")
            else:
                print(f"| {w} days | {b} | - | - | {v['verdict']} |")
            if (w, b) != (window, weeks):
                if v["ci"]:
                    total += 1
                    same += v["verdict"] == r["verdict"]
        print()
        if total == 0:
            print("No other setting left enough to read, so this shows nothing about how firm the reading is.")
        elif same == total:
            print("The reading is the same under every setting that could be read.")
        else:
            print(f"The reading changes under {total - same} of {total} other settings, so treat it as provisional and "
                  "read it again after more launches.")
        if r["verdict"] == LIFT_VERDICTS[0]:
            top = max(good, key=lambda e: e["log"])
            rest = [e["log"] for e in good if e is not top]
            _, lo2, _ = welch(rest, ordinary)
            nm = " with ".join(cell(l["name"]) for l in top["items"])
            if lo2 > 0:
                print(f"It also holds without the best launch ({nm}).")
            else:
                print(f"It does not hold without the best launch ({nm}): one launch is carrying it.")
        print()

    print("## What this does not show\n")
    print("- Cause. A supplier's release can bring sign-ups to everyone in the category, launched or not.")
    print("- Whether the extra sign-ups stay or pay. Compare their retention and conversion with an ordinary week's.")
    print("- Anything else that happened on the same days, unless you passed it with --other.")
    print(f"\nOur rules of thumb, not standards: {MIN_EVENTS} launch events and {MIN_ORDINARY} ordinary weeks before a verdict, "
          f"{MIN_LAG_EVENTS} events before lag is set against lift, {MIN_PACKET_GROUP} on each side of the packet comparison, and "
          f"{MIN_BASE_SIGNUPS} expected sign-ups in a window.")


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
    sys.stdout.write(buf.getvalue())


if __name__ == "__main__":
    _run()
