#!/usr/bin/env python3
"""Which one-click presets to promote, keep or retire, from weekly uses and shares (or repeat or finished uses).
Standard library only (Python 3.8+).

    python preset_ledger.py presets.csv

INPUT, one row per preset per week, no gaps between a preset's first and last week:

    preset,week,uses,shares,signups,repeats,finished,launched
    Balcony Herbs,2026-09-07,412,31,6,140,305,2026-05-12

  week     any fixed weekday that names the week, YYYY-MM-DD (all rows on the same weekday)
  uses     times the preset was run that week (0 if none)
  shares   public shares of its output that week
           (may be left out when there is a repeats or finished column)
  signups  optional: sign-ups credited to it that week by a tracked link
  repeats  optional: uses that week by someone who had already run this preset in an earlier week
  finished optional: uses that week whose result was completed and exported or downloaded
  launched optional: the day the preset went live, the same on each of its rows, blank if unknown

METHOD
  Share velocity is shares divided by uses over the most recent weeks (default 4). Each preset is
  compared with the median preset. Intervals are corrected for the number of presets read and widened
  by how much weekly shares really bounce, so one lucky week does not make a winner. Where output is
  never shown to anyone, repeat uses take the place of shares (--by repeats), or finished uses where the
  job is also done only once (--by finished). Repeat use builds up with age, so on repeats a preset is
  retired only against presets read at its own age or younger, and promoted only against presets read at
  its own age or older. Uses are compared with the median readable preset, not the mean, so one very
  large preset cannot make the others look dead.
"""
import argparse
import contextlib
import csv
import datetime
import io
import math
import re
import statistics
import sys

VERDICTS = ("promote", "keep", "retire", "too new to read")
# the numbers below are our rules of thumb
MIN_WEEKS = 4              # weeks live before a preset is read
OLD_WEEKS = 8              # weeks live after which too few uses is itself the finding
MIN_READABLE = 5           # presets with enough data needed before any is compared
MIN_EACH = 5               # shares per readable preset, on average, needed before presets are ranked on them
DEAD_SHARE = 0.10          # dead weight: too few uses to read, and under 10% of the median readable preset's
CARRY = 0.80               # "how many presets carry 80% of uses"
MIN_TREND_SHARES = 10      # shares needed in each period before a trend is read
MEASURES = {"shares": (1, "shared"), "repeats": (3, "returned to"), "finished": (4, "finished")}
NOUN = {"shares": "shares", "repeats": "repeat uses", "finished": "finished uses"}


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


def plural(n, one, many=None):
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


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


def z_for(alpha):
    return statistics.NormalDist().inv_cdf(1 - alpha / 2)


def rate_interval(shares, uses, phi, z):
    """Byar limits for a count, on the count scaled down by the overdispersion phi."""
    x = shares / phi
    lo = 0.0 if x <= 0 else x * max(0.0, 1 - 1 / (9 * x) - z / (3 * math.sqrt(x))) ** 3
    y = x + 1
    hi = y * (1 - 1 / (9 * y) + z / (3 * math.sqrt(y))) ** 3
    return lo * phi / uses, hi * phi / uses


def read_ledger(path):
    header, rows = load_csv(path, ["preset", "week", "uses"], ["shares", "signups", "repeats", "finished", "launched"])
    if not any(c in header for c in MEASURES):
        fail(f"{path} has no column 'shares'; add public shares per week, or 'repeats' or 'finished' if the output is never "
             "shown to anyone.")
    has = {c: c in header for c in ("shares", "signups", "repeats", "finished", "launched")}
    presets, weekday = {}, None
    for i, r in rows:
        name = parse_label(r["preset"], f"Row {i} preset")
        key = name.lower()
        w = parse_date(r["week"], f"Row {i} week")
        if weekday is None:
            weekday = (w.weekday(), i)
        elif w.weekday() != weekday[0]:
            fail(f"Row {i}: week {w} falls on a different weekday from row {weekday[1]}. Name every week by the same "
                 "weekday, for example its Monday.")
        born = parse_date(r["launched"], f"Row {i} launched") if has["launched"] and r["launched"] else None
        p = presets.setdefault(key, {"name": name, "weeks": {}, "born": born})
        if p["born"] != born:
            fail(f"Row {i}: '{name}' has two different values in 'launched'. Give the same launch date on each of its rows.")
        if born and w + datetime.timedelta(days=6) < born:
            fail(f"Row {i}: '{name}' has a row for week {w}, before its launch date {born}. Correct the date or leave the "
                 "row out.")
        if p["name"] != name:
            fail(f"Row {i}: '{name}' and '{p['name']}' differ only in capitals. Use one spelling.")
        if w in p["weeks"]:
            fail(f"'{name}' has two rows for week {w}. Give one row per preset per week.")
        n = {c: parse_count(r[c], f"Row {i} {c}") if c == "uses" or has[c] else 0
             for c in ("uses", "shares", "signups", "repeats", "finished")}
        if n["repeats"] > n["uses"]:
            fail(f"Row {i}: repeats is {n['repeats']}, more than the {n['uses']} uses that week. Count only uses by people "
                 "who had run it in an earlier week.")
        if n["finished"] > n["uses"]:
            fail(f"Row {i}: finished is {n['finished']}, more than the {n['uses']} uses that week; count each use once.")
        p["weeks"][w] = (n["uses"], n["shares"], n["signups"], n["repeats"], n["finished"])
    week = datetime.timedelta(days=7)
    for p in presets.values():
        ws = sorted(p["weeks"])
        for a, b in zip(ws, ws[1:]):
            if b - a != week:
                fail(f"'{p['name']}' has no row for week {a + week}. Give every week from its first to its last, with 0 "
                     "for a week without uses.")
    if all(x[0] == 0 for p in presets.values() for x in p["weeks"].values()):
        fail(f"{path} has no uses at all; there is nothing to read.")
    return presets, has


def analyse(presets, recent, min_uses, margin, has, by=None):
    week = datetime.timedelta(days=7)
    last = max(max(p["weeks"]) for p in presets.values())
    first = min(min(p["weeks"]) for p in presets.values())
    start = last - (recent - 1) * week
    live, gone = [], []
    for p in presets.values():
        ws = sorted(p["weeks"])
        if ws[-1] < last:
            gone.append(p["name"])
            continue
        rec = [p["weeks"][w] for w in ws if w >= start]
        pri = [p["weeks"][w] for w in ws if start - recent * week <= w < start]
        # without a launch date, age is only the rows in the file; a preset there from the first week may be older
        age = max(len(ws), (last - p["born"]).days // 7 + 1) if p["born"] else len(ws)
        live.append({"name": p["name"], "age": age, "older": p["born"] is None and ws[0] == first, "rec": rec, "pri": pri,
                     "weeks": p["weeks"], "orphan": any(x[1] > 0 and x[0] == 0 for x in rec)})
    auto = by is None
    if auto:
        by = "shares" if any(x[1] for q in live for x in q["rec"]) or not (has["repeats"] or has["finished"]) else \
            "repeats" if has["repeats"] else "finished"
    col, done = MEASURES[by]
    for q in live:
        rec, pri = q["rec"], q["pri"]
        q.update({"U": sum(x[0] for x in rec), "S": sum(x[col] for x in rec), "G": sum(x[2] for x in rec),
                  "PU": sum(x[0] for x in pri), "PS": sum(x[col] for x in pri)})
    total = sum(q["U"] for q in live)
    read = [q for q in live if q["age"] >= MIN_WEEKS and q["U"] >= min_uses]
    typical = statistics.median([q["U"] for q in read]) if read else 0
    res = {"live": live, "gone": gone, "read": read, "total": total, "typical": typical, "last": last, "start": start,
           "first": first, "by": by, "auto": auto, "zero": all(q["S"] == 0 for q in live), "ok": len(read) >= MIN_READABLE}
    for q in live:
        q["rate"] = q["S"] / q["U"] if q["U"] else None
    # with a median of 0, or a handful of shares in all, "more than the median" means nothing
    res["sparse"] = bool(read) and (statistics.median([q["rate"] for q in read]) == 0
                                    or sum(q["S"] for q in read) < MIN_EACH * len(read))
    for q in live:
        q["low"] = q["age"] >= OLD_WEEKS and q["U"] < min_uses and q["U"] < DEAD_SHARE * typical
        q["ci"], q["trend"] = None, "-"
    if not res["ok"] or res["zero"] or res["sparse"]:
        return res

    # overdispersion: how much weekly shares bounce around each preset's own rate, against pure chance
    def chi(q, period="rec"):
        c, df = 0.0, -1
        uses = sum(x[0] for x in q[period])
        rate = sum(x[col] for x in q[period]) / uses if uses else 0.0
        for x in q[period]:
            u, s = x[0], x[col]
            if u > 0:
                e = rate * u
                c += (s - e) ** 2 / e if e > 0 else 0.0
                df += 1
        return c, max(0, df)
    parts = [chi(q) for q in read if q["S"] > 0]
    df = sum(d for _, d in parts)
    pooled = max(1.0, sum(c for c, _ in parts) / df) if df else 1.0
    z = z_for(0.05 / len(read))
    res["phi"], res["z"] = pooled, z
    res["median"] = statistics.median([q["rate"] for q in read])
    g_rate = statistics.median([q["G"] / q["U"] for q in read])
    trends = [q for q in read if len(q["pri"]) == recent and q["S"] >= MIN_TREND_SHARES and q["PS"] >= MIN_TREND_SHARES
              and q["PU"] > 0]
    zt = z_for(0.05 / len(trends)) if trends else 0.0
    for q in read:
        c, d = chi(q)
        q["phi"] = max(pooled, c / d if d else 1.0)
        q["ci"] = rate_interval(q["S"], q["U"], q["phi"], z)
        if by != "shares":
            q["ci"] = (q["ci"][0], min(1.0, q["ci"][1]))
        q["signs_up"] = q["G"] > 0 and q["G"] / q["U"] >= g_rate
    for q in live:
        q["low_lo"] = rate_interval(q["S"], q["U"], pooled, z)[0] if q["low"] and q["U"] else 0.0
    for q in trends:
        ch = math.log(q["rate"] / (q["PS"] / q["PU"]))
        c, d = chi(q, "pri")
        h = zt * math.sqrt(q["phi"] / q["S"] + max(pooled, c / d if d else 1.0) / q["PS"])
        q["trend"] = "rising" if ch - h > 0 else "falling" if ch + h < 0 else "steady"

    def rate_at(p, age):
        """Rate over the weeks that ended when the preset was this many weeks old, or None if that is not in the file."""
        end = last - (p["age"] - age) * week
        xs = [p["weeks"].get(end - k * week) for k in range(recent)]
        xs = [x for x in xs if x is not None]
        uses = sum(x[0] for x in xs)
        return sum(x[col] for x in xs) / uses if len(xs) >= min(recent, age, MIN_WEEKS) and uses >= min_uses else None

    for q in live:
        # "down" is what a low rate is set against, "up" what a high rate is set against
        q["down"] = q["up"] = res["median"]
        q["peers"] = len(read)
        if by == "repeats":
            down, up = [], []
            for p in read:
                if p is q:
                    down.append(q["rate"])
                    up.append(q["rate"])
                    continue
                # an unknown age ("+") is a minimum: it may only be used where being older cannot explain the gap
                same = rate_at(p, q["age"]) if p["age"] >= q["age"] and not p["older"] else None
                if not p["older"]:
                    down.append(p["rate"] if p["age"] < q["age"] else same)
                if not q["older"] and p["age"] >= q["age"]:
                    up.append(same if same is not None else p["rate"])
            down, up = [x for x in down if x is not None], [x for x in up if x is not None]
            q["down"] = statistics.median(down) if len(down) >= MIN_READABLE else None
            q["up"] = statistics.median(up) if len(up) >= MIN_READABLE else None
            q["peers"] = max(len(down), len(up))

    def judge(q, m):
        """Verdict and reason for one preset at comparison margin m."""
        if q["low"]:
            if q["up"] and q["low_lo"] > (1 + m) * q["up"]:
                return VERDICTS[1], f"few uses, but {done} far more than the median: show it to more people before judging"
            return VERDICTS[2], (f"dead weight: under {pct(DEAD_SHARE, 0)} of the median readable preset's uses after "
                                 f"{'at least ' if q['older'] else ''}{q['age']} weeks")
        if q["ci"] is None:
            if q["age"] < OLD_WEEKS:
                return VERDICTS[3], ((f"{q['age']} of {MIN_WEEKS} weeks live" if q["age"] < MIN_WEEKS
                                      else f"{q['U']} of {min_uses} uses")
                                     + ("; may be older than this file shows, add its launch date" if q["older"] else ""))
            return VERDICTS[1], f"too few uses to read its {NOUN[by]}, too many to call dead"
        lo, hi = q["ci"]
        if q["up"] is None and q["down"] is None:
            return VERDICTS[1], (f"not compared: fewer than {MIN_READABLE} presets can be read at its age"
                                 + (", and its own launch date is missing" if q["older"] else ""))
        than = "the median preset" if by != "repeats" else "the median preset at a like age"
        if q["up"] and lo > (1 + m) * q["up"]:
            if q["trend"] == "falling":
                return VERDICTS[1], f"{done} far more than the median, but falling: do not put more behind it"
            return VERDICTS[0], f"{done} clearly more than {than}"
        if q["down"] and hi < (1 - m) * q["down"]:
            rarely = "finished less often than most" if by == "finished" else f"rarely {done}"
            if q["U"] >= typical:
                return VERDICTS[1], (f"{rarely} but used at least as much as the median preset: "
                                     + {"shares": "people want it for themselves", "repeats": "a job people do once",
                                        "finished": "people want it, so find where they stop"}[by])
            if q["signs_up"]:
                return VERDICTS[1], f"{rarely} but brings its part of sign-ups"
            if by == "repeats" and q["age"] < OLD_WEEKS:
                return VERDICTS[1], (f"rarely returned to so far, but under {OLD_WEEKS} weeks old, and repeat use takes time "
                                     "to build")
            return VERDICTS[2], (f"{done} clearly less than the median{' at a like age' if by == 'repeats' else ''} and used less "
                                 "than the median preset")
        if by == "repeats":
            if q["down"] is None:
                return VERDICTS[1], "not clearly above presets of its age or older; too few at its age or younger to say it is low"
            if q["up"] is None:
                return VERDICTS[1], "not clearly below presets of its age or younger; its age could explain a high rate"
            return VERDICTS[1], "not clearly different from the median at a like age"
        return VERDICTS[1], "not clearly different from the median"
    res["judge"] = judge
    for q in live:
        q["verdict"], q["why"] = judge(q, margin)
        alt = {judge(q, margin * f)[0] for f in (0.9, 1.1)} - {q["verdict"]}
        if alt:
            q["why"] += f"; too close to call against \"{sorted(alt)[0]}\""
        q["over"] = by == "shares" and q["S"] > q["U"]
        if q["over"]:
            q["why"] += "; more shares than uses, see \"Check the share count\""
    return res


def age_text(q):
    return f"{q['age']}{'+' if q['older'] else ''}"


def share_check(r):
    """Shares that cannot belong to the uses beside them, said in every report."""
    odd = [q for q in r["live"] if q["orphan"]]
    if odd:
        print("## Check the rows\n")
        print(f"{', '.join(cell(q['name']) for q in odd)}: shares in a week with 0 uses. Either the uses are missing or the "
              "shares belong to an earlier week. Correct the file before acting on this preset.\n")


def age_note(r):
    n = sum(1 for q in r["live"] if q["older"])
    if n:
        print(f"Weeks marked + are a minimum: {n} of {plural(len(r['live']), 'preset')} {'is' if n == 1 else 'are'} in the file from its first week "
              f"({r['first']}) with no launch date, so the script assumes {'it' if n == 1 else 'they'} started then. An older preset with few uses "
              "can look new this way. Export the full history or add a 'launched' column.\n")


def main():
    ap = argparse.ArgumentParser(description="Promote, keep or retire one-click presets from weekly uses and shares.",
                                 allow_abbrev=False)
    ap.add_argument("ledger", help="CSV with preset, week, uses, shares and optionally signups, repeats, finished, launched")
    ap.add_argument("--recent", default="4", help="weeks that count as recent, 4 to 12 (default 4)")
    ap.add_argument("--min-uses", default="200", help="recent uses a preset needs before its shares are read, at "
                    "least 50 (default 200)")
    ap.add_argument("--margin", default="0.25", help="how far above or below the median preset counts as different "
                    "(default 0.25, that is 25%%)")
    ap.add_argument("--by", choices=tuple(MEASURES), default=None, help="what presets are ranked on: public shares; repeat "
                    "uses where output is never shown to anyone; finished uses where the job is also done only once "
                    "(default shares, or when there are none, repeats and then finished if the column is given)")
    a = ap.parse_args()
    recent = parse_count(a.recent, "--recent")
    if not 4 <= recent <= 12:
        fail(f"--recent is {recent}; use 4 to 12 weeks.")
    min_uses = parse_count(a.min_uses, "--min-uses")
    if min_uses < 50:
        fail(f"--min-uses is {min_uses}; below 50 uses a share rate says nothing.")
    margin = parse_rate(a.margin, "--margin")
    if not 0 < margin < 1:
        fail("--margin must be above 0 and below 1, for example 0.25.")
    presets, has = read_ledger(a.ledger)
    if a.by and not has[a.by]:
        fail(f"--by {a.by} needs a '{a.by}' column, and {a.ledger} has none.")
    has_signups = has["signups"]
    r = analyse(presets, recent, min_uses, margin, has, a.by)
    by = r["by"]
    noun = NOUN[by]
    head = noun[0].upper() + noun[1:]
    live = sorted(r["live"], key=lambda q: (-q["U"], q["name"]))

    print("# Preset ledger\n")
    print(f"{plural(len(live), 'live preset')}, read over the {recent} weeks starting {r['start']} to {r['last']} "
          f"({plural(r['total'], 'use')})."
          + (f" Left out as already retired, because they have no row for the last week: {len(r['gone'])}." if r["gone"] else "")
          + "\n")
    if not r["ok"]:
        print("## Too small to read\n")
        print(f"{plural(len(r['read']), 'preset')} {'has' if len(r['read']) == 1 else 'have'} at least {MIN_WEEKS} weeks and "
              f"{min_uses} recent uses; at least "
              f"{MIN_READABLE} are needed before one preset can be compared with the others. No preset is called.\n")
        age_note(r)
        print(f"| Preset | Weeks live | Recent uses | {head} |")
        print("|---|---|---|---|")
        for q in live:
            print(f"| {cell(q['name'])} | {age_text(q)} | {q['U']:,} | {q['S']:,} |")
        print()
        share_check(r)
        return
    if r["zero"] or r["sparse"]:
        if r["zero"]:
            print(f"## Cannot rank: no {noun} recorded\n")
            print(f"No {noun} were counted in any of these weeks, so this ledger cannot say which "
                  "presets to promote or retire. No preset is called.\n")
        else:
            print(f"## Cannot rank on {noun} yet: almost none recorded\n")
            got = sum(q["S"] for q in r["read"])
            idle = sum(1 for q in r["read"] if q["S"] == 0)
            print(f"The {len(r['read'])} readable presets have {plural(got, noun[:-1])} between them, and {idle} of them "
                  f"{'has' if idle == 1 else 'have'} none. Ranking needs a median above 0 and an average of at least {MIN_EACH} per "
                  "readable preset (our rule of thumb): below that, being above or below the median means nothing. No preset is "
                  "called. Wait for more, or read more weeks together with --recent.\n")
        if by == "finished":
            print("Check that completed exports or downloads are being logged, and tied to the use that made them.\n")
        elif by == "repeats":
            print("Check that repeats are being logged: a use counts when the same person ran the same preset in an earlier "
                  "week." + (" If the job is done only once, run again with --by finished." if has["finished"] else "") + "\n")
        elif has["repeats"] or has["finished"]:
            other = "repeats" if has["repeats"] else "finished"
            print(f"The file has a {other} column: run again with --by {other}.\n")
        else:
            print("If the output is shown to others, collect public shares per preset per week. If it never is, collect repeat "
                  "uses: log who ran which preset, then add a 'repeats' column with the uses each week by people who had "
                  "already run that preset in an earlier week. If the job is also done only once, log completed exports or "
                  "downloads instead, in a 'finished' column.\n")
        age_note(r)
        share_check(r)
        print(f"| Preset | Weeks live | Recent uses | {head} |")
        print("|---|---|---|---|")
        for q in live:
            print(f"| {cell(q['name'])} | {age_text(q)} | {q['U']:,} | {q['S']:,} |")
        low = [cell(q["name"]) for q in live if q["low"]]
        if low:
            print(f"\nUses alone show one thing: {', '.join(low)} had under {pct(DEAD_SHARE, 0)} of the median readable "
                  f"preset's {r['typical']:,.0f} uses after {OLD_WEEKS} weeks or more. Look at {'it' if len(low) == 1 else 'them'} by hand.")
        return
    if by == "repeats":
        print("Ranked on repeat uses" + (", because no shares are recorded" if r["auto"] else "")
              + ": the part of each preset's uses made by people who had run it in an earlier week.\n")
        print("Repeat use builds up with age, so each preset is set against others read when they were its age, using their "
              "earlier weeks where the file has them. A low rate is also set against younger presets, and a high rate against "
              f"older ones, where age works against the finding. With fewer than {MIN_READABLE} to compare, no call is made on "
              "repeats.\n")
        lost = [q for q in r["read"] if q["up"] is None and q["down"] is None]
        if lost:
            print(f"{plural(len(lost), 'preset')} could not be compared. "
                  + ("Add a 'launched' column with each launch date, and export the weeks since launch: without them, age could explain any gap.\n" if any(q["older"] for q in r["read"]) else
                     "They get a call once more presets have been live as long.\n"))
    if by == "finished":
        print("Ranked on finished uses" + (", because no shares are recorded" if r["auto"] else "")
              + ": the part of each preset's uses whose result was completed and exported or downloaded.\n")
    if by != "shares" and (1 + margin) * r["median"] >= 1:
        print(f"At this margin no preset near the median age can be promoted, because the median is already {pct(r['median'], 0)}. "
              "Use a smaller --margin, for example 0.10.\n" if by == "repeats" else
              f"At this margin no preset can be promoted, because the median is already {pct(r['median'], 0)}. Use a smaller "
              "--margin, for example 0.10.\n")

    counts = {v: sum(1 for q in live if q["verdict"] == v) for v in VERDICTS}
    print("## Verdicts\n")
    print(", ".join(f"{counts[v]} {v}" for v in VERDICTS) + ".\n")
    print(f"The median readable preset gets {100 * r['median']:.1f} {head.lower()} per 100 uses, on {r['typical']:,.0f} uses.\n")
    age_note(r)
    share_check(r)
    print(f"| Preset | Weeks live | Uses | {head} per 100 uses | Interval |"
          + (" Median at a like age |" if by == "repeats" else "") + f" {'Velocity trend' if by == 'shares' else 'Trend'} |"
          + (" Sign-ups per 100 uses |" if has_signups else "") + " Verdict | Why |")
    print("|---|---|---|---|---|---|" + ("---|" if by == "repeats" else "") + ("---|" if has_signups else "") + "---|---|")
    order = {v: i for i, v in enumerate(("promote", "retire", "keep", "too new to read"))}
    for q in sorted(live, key=lambda q: (order[q["verdict"]], -q["U"], q["name"])):
        rate = f"{100 * q['rate']:.1f}" if q["ci"] else "-"
        ci = f"{100 * q['ci'][0]:.1f} to {100 * q['ci'][1]:.1f}" if q["ci"] else "not read"
        g = (f" {100 * q['G'] / q['U']:.1f} |" if q["ci"] else " - |") if has_signups else ""
        like = ""
        if by == "repeats":
            ref = q["down"] if q["up"] is None or (q["down"] is not None and q["rate"] is not None and q["rate"] < q["down"]) else q["up"]
            like = f" {100 * ref:.1f} |" if q["ci"] and ref is not None else " - |"
        print(f"| {cell(q['name'])} | {age_text(q)} | {q['U']:,} | {rate} | {ci} |{like} {q['trend']} |{g} {q['verdict']} | {q['why']} |")
    print()
    print(f"Intervals are 95% across all {len(r['read'])} readable presets together (each is wider than 95% alone). "
          + (f"They are widened because weekly {noun} vary {r['phi']:.1f} times as much as chance alone. "
             if r["phi"] >= 1.05 else f"Weekly {noun} vary about as much as chance alone, so few needed further widening. ")
          + f"The trend compares the "
          f"last {recent} weeks with the {recent} before.\n")

    over = [q for q in live if q["over"]]
    if over:
        print("## Check the share count\n")
        print(f"{', '.join(cell(q['name']) for q in over)}: more shares than uses. One use makes one result, so reshares by "
              "viewers, or several posts of the same result, are being counted. The rate then measures how far a result "
              "travelled, not how many uses were shared; one popular result can carry it, and its interval is too narrow. "
              "Count each use as shared or not, the same way for every preset, before acting on this verdict.\n")

    print("## Portfolio\n")
    run, n = 0, 0
    for q in live:
        if run >= CARRY * r["total"]:
            break
        run += q["U"]
        n += 1
    dead = [q for q in live if q["low"] and q["verdict"] == VERDICTS[2]]
    print(f"- {n} of {len(live)} presets {'carries' if n == 1 else 'carry'} {pct(run / r['total'], 0)} of recent uses.")
    print(f"- {len(dead)} {'is' if len(dead) == 1 else 'are'} dead weight ({OLD_WEEKS} weeks or older, too few uses to read, and under {pct(DEAD_SHARE, 0)} of "
          f"the median readable preset's {r['typical']:,.0f} uses). {'It holds' if len(dead) == 1 else 'Together they hold'} "
          f"{pct(sum(q['U'] for q in dead) / r['total'])} of uses.")
    young = [q for q in live if q["age"] < OLD_WEEKS]
    print(f"- {len(young)} {'is' if len(young) == 1 else 'are'} younger than {OLD_WEEKS} weeks and {'holds' if len(young) == 1 else 'hold'} {pct(sum(q['U'] for q in young) / r['total'], 0)} "
          "of uses.\n")

    print("## Sensitivity to the comparison margin\n")
    print("| Margin around the median | Promote | Keep | Retire | Too new |")
    print("|---|---|---|---|---|")
    for m in sorted({margin, 0.10, 0.25, 0.50}):
        vs = [r["judge"](q, m)[0] for q in live]
        print(f"| {pct(m, 0)}{' (used)' if m == margin else ''} | {vs.count('promote')} | {vs.count('keep')} | "
              f"{vs.count('retire')} | {vs.count('too new to read')} |")
    print()
    print("## What this does not show\n")
    print(f"- Whether {noun} bring sign-ups. " + ("Credited sign-ups depend on your link tracking; sign-ups "
          "without a link are missed." if has_signups else "Add a signups column from tracked links to see it."))
    cause = {"shares": ("sharing", "share a lot"), "repeats": ("return", "come back"), "finished": ("finish", "finish")}[by]
    print(f"- Whether a preset caused the {cause[0]}, or was used by people who {cause[1]} anyway. Only a random split of who sees it can tell.")
    if by == "shares":
        print("- Shares you cannot see: private messages and downloads posted elsewhere are not counted.")
    elif by == "repeats":
        print("- How many people are behind the repeats. A few heavy users can carry a preset; check the count of people.")
    else:
        print("- Whether the finished result was any good, or used. Ask a few people who exported one.")
    print(f"\nOur rules of thumb, not standards: {MIN_WEEKS} weeks before a preset is read and {OLD_WEEKS} before few uses count "
          f"against it, {min_uses} recent uses, {MIN_READABLE} readable presets, the {pct(margin, 0)} margin around the median, "
          f"and {pct(DEAD_SHARE, 0)} of the median's uses for dead weight.")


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
