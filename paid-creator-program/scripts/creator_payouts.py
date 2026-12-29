#!/usr/bin/env python3
"""What a paid creator programme bought, and whether it was fit to pay for. Standard library only (Python 3.8+).

INPUT: a CSV with one row per paid post.

    post_id          unique identifier or link
    creator          one spelling per creator
    platform         one spelling per platform
    date             posting date, YYYY-MM-DD
    fee              fixed amount paid for the post. Write 0 for free product; the post still needs a label
    bonus            performance pay for the post (0 if none)
    views_24h        views 24 hours after posting
    views_7d         views on day 7. Blank means the post is not 7 days old yet
    engagement       likes, comments, shares and saves on day 7, as one number
    disclosed        yes or no: does the live post itself carry a clear paid label? (n, false and 0 are read as no; only yes is yes)
    tracked_signups  optional. Sign-ups through this post's own link or code. Blank means not tracked
    group            optional. A label to compare, such as content type or kind of page

DEFAULT MODE (a fee per approved post plus bonuses)

    python creator_payouts.py posts.csv --signup-value 30 --cap-per-video 400 --cap-per-day 500

PER-VIEW MODE (clipping: a rate per 1,000 views with a cap per clip)

    python creator_payouts.py clips.csv --per-view --rate 2 --cap-per-video 150

In per-view mode fee, bonus and views_24h are optional. Without fee and bonus the cost of a clip is worked out from
the rate and the cap; with them, what was paid is compared with what the terms say.

Numbers use a full stop for decimals and no thousands separators.
"""
import argparse
import bisect
import contextlib
import csv
import datetime
import io
import math
import re
import statistics
import sys

V_STOP = "stop: paid posts without disclosure"
V_VIEWS = "buying views at {} per 1,000: sign-ups not tracked"
V_PAYS = "pays back"
V_NOT = "does not pay back"
V_CLOSE = "too close to call"
V_SMALL = "too small to read"

MIN_POSTS = 20              # posts with day-7 views before any overall reading
MIN_CREATORS_VIEWS = 5      # creators before a cost per 1,000 views is read
MIN_CREATORS_PAYBACK = 10   # creators before payback is read
MIN_SIGNUPS = 30            # tracked sign-ups before payback is read
MIN_CREATOR_SIGNUPS = 10    # tracked sign-ups before one creator is named on cost per sign-up
MIN_COVERAGE = 0.80         # share of spend that must sit on tracked posts
CLOSE_FLIP = 0.10           # a verdict that flips when an input moves 10% is too close to call
OUT_MIN_POSTS = 20          # posts on a platform before views are checked against engagement
OUT_MIN_VIEWS = 500         # posts under this many views are not checked
OUT_Z = 3.5                 # robust distance from the platform's usual engagement rate
OUT_RATIO = 3.0             # and at least this many times above or below it
LIST_MAX = 15               # longest list of posts printed
MIN_SIZE, MAX_SIZE = 1e-6, 1e15   # any number outside this range, other than 0, is a slip and would break the sums


STOP_NOTE = [""]            # set while a file is read, so a refusal cannot hide posts already marked as unlabelled


def fail(msg):
    print(msg + STOP_NOTE[0], file=sys.stderr)
    sys.exit(2)


def _plain_error(self, message):
    msg = str(message).strip()
    msg = msg[:1].upper() + msg[1:]
    if not msg.endswith("."):
        msg += "."
    fail(msg + " Run with --help to see the options.")


argparse.ArgumentParser.error = _plain_error


# ---------------------------------------------------------------- parsing

NUM = re.compile(r"^[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?$")


def parse_number(text, name, whole=False, positive=False):
    s = str(text).strip()
    if s == "":
        fail(f"{name} is blank; a number is needed.")
    if s.lower().lstrip("+-") in ("nan", "inf", "infinity"):
        fail(f"{name} is '{s}'; it must be a finite number.")
    if "," in s:
        fail(f"{name} is '{s}'; use a full stop for decimals and no thousands separators (1.5, 12000).")
    if not NUM.match(s):
        fail(f"{name} is '{s}', which is not a plain number.")
    x = float(s)
    if math.isinf(x):
        fail(f"{name} is '{s}'; it must be a finite number.")
    if x < 0:
        fail(f"{name} is {s}; it cannot be negative.")
    if positive and x == 0:
        fail(f"{name} is {s}; it must be more than 0.")
    if x != 0 and not MIN_SIZE <= x <= MAX_SIZE:
        fail(f"{name} is {s}; a number this {'small' if x < 1 else 'large'} is taken as a slip (the range is 0.000001 "
             "to 1,000,000,000,000,000).")
    if whole:
        if x != int(x):
            fail(f"{name} is {s}; it must be a whole number.")
        return int(x)
    return x


def parse_date(text, name):
    s = text.strip()
    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", s):
        fail(f"{name} is '{s}'; write every date as YYYY-MM-DD.")
    try:
        return datetime.date(int(s[:4]), int(s[5:7]), int(s[8:10]))
    except ValueError:
        fail(f"{name} is '{s}', which is not a real date.")


def is_no(text):
    """A common way of writing no, in any case, with or without one trailing full stop. Yes has no such leeway."""
    t = text.strip(' "').lower()
    return (t[:-1] if t.endswith(".") else t) in ("no", "n", "false", "0")


def says_no(cells, i, width):
    """Does this row say no under disclosed (column i)? A row with cells missing or left over is read at every place
    the column can have moved to; if both yes and no turn up there, it is not counted."""
    if len(cells) == width:
        return is_no(cells[i])
    lo, hi = sorted((i, i + len(cells) - width))
    near = {c.strip(' "').lower() for c in cells[max(lo, 0):hi + 1]}
    # a 0 in a row that has shifted may be a count from the next column, so it is not taken as a no there
    return any(is_no(c) and c.rstrip(".") != "0" for c in near) and "yes" not in near


def set_stop_note(raw, rows):
    """Count the posts already marked as unlabelled, before anything else in the file is checked. Where quotes or cell
    counts are broken the file is also read line by line, since a stray quote can swallow the rows after it."""
    tables = [rows] if rows else []
    if not rows or any(len(r) != len(rows[0]) for r in rows):
        tables.append([ln.split(",") for ln in raw.splitlines() if ln.strip(" ,")])
    marked = 0
    for table in tables:
        header = [h.strip(' "').lower() for h in table[0]] if table else []
        if header.count("disclosed") == 1:
            i = header.index("disclosed")
            marked = max(marked, sum(1 for r in table[1:] if says_no(r, i, len(header))))
    if marked:
        STOP_NOTE[0] = (f" Do not wait for that repair to act: {plural(marked, 'row')} in this file already "
                        f"{'says' if marked == 1 else 'say'} disclosed no, which is a stop whatever the rest "
                        "shows.")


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
    if not raw.strip():
        fail(f"{path} is empty. Expected a header row with: {', '.join(required)}.")
    rows = []
    try:
        reader = csv.reader(io.StringIO(raw), strict=True)
        for r in reader:
            if any(c.strip() for c in r):
                rows.append((reader.line_num, r))
    except csv.Error as e:
        set_stop_note(raw, None)
        fail(f"{path} is not a readable CSV near line {reader.line_num}: {e}.")
    if not rows:
        fail(f"{path} holds only commas and blank lines. Expected a header row with: {', '.join(required)}.")
    header = [h.strip().lower() for h in rows[0][1]]
    if len(header) == 1 and ";" in header[0]:
        fail(f"{path} looks semicolon-delimited. Save it as a comma-separated CSV with full stops for decimals.")
    if len(header) == 1 and "\t" in header[0]:
        fail(f"{path} looks tab-delimited. Save it as a comma-separated CSV.")
    set_stop_note(raw, [r for _, r in rows])
    if "" in header:
        fail(f"{path} has a blank column name in the header (column {header.index('') + 1}).")
    for h in header:
        if header.count(h) > 1:
            fail(f"Column '{h}' appears twice in the header of {path}.")
    for c in required:
        if c not in header:
            fail(f"{path} has no column '{c}' (found: {', '.join(header)}).")
    out = []
    for line, r in rows[1:]:
        if len(r) != len(header):
            hint = "; a decimal comma such as 1,5 splits one value into two cells" if len(r) > len(header) else ""
            fail(f"Row {line} of {path} has {len(r)} cells; the header has {len(header)}{hint}.")
        out.append((line, {h: c.strip() for h, c in zip(header, r)}))
    if not out:
        fail(f"{path} has a header but no data rows.")
    return header, out, [h for h in header if h not in required and h not in optional]


class Post:
    __slots__ = ("pid", "creator", "platform", "date", "paid", "v24", "v7", "eng", "disclosed", "signups",
                 "group", "due", "flag")


def one_spelling(seen, value, what, line):
    if value == "":
        fail(f"Row {line}: {what} is blank.")
    key = " ".join(value.lower().split())
    if seen.setdefault(key, value) != value:
        fail(f"Row {line}: {what} '{value}' was written '{seen[key]}' earlier; use one spelling, so they are not "
             "counted as two.")
    return value


def read_posts(path, per_view, rate, cap):
    base = ["post_id", "creator", "platform", "date"]
    if per_view:
        required = base + ["views_7d", "engagement", "disclosed"]
        optional = ["fee", "bonus", "views_24h", "tracked_signups", "group"]
    else:
        required = base + ["fee", "bonus", "views_24h", "views_7d", "engagement", "disclosed"]
        optional = ["tracked_signups", "group"]
    header, rows, ignored = load_csv(path, required, optional)
    if ("fee" in header) != ("bonus" in header):
        fail(f"{path} has only one of the columns fee and bonus; give both, or neither in --per-view mode.")
    has_paid = "fee" in header
    posts, ids, names, plats, groups = [], {}, {}, {}, {}
    for line, r in rows:
        at = f"Row {line}"
        p = Post()
        p.pid = r["post_id"]
        if p.pid == "":
            fail(f"{at}: post_id is blank.")
        if p.pid in ids:
            fail(f"{at}: post_id '{p.pid}' already appears in row {ids[p.pid]}; write one row per post.")
        ids[p.pid] = line
        p.creator = one_spelling(names, r["creator"], "creator", line)
        p.platform = one_spelling(plats, r["platform"], "platform", line)
        p.group = one_spelling(groups, r["group"], "group", line) if "group" in header else None
        p.date = parse_date(r["date"], f"{at} date")
        d = r["disclosed"].lower()
        if d != "yes" and not is_no(d):
            fail(f"{at}: disclosed is '{r['disclosed']}'; open the post and write yes or no, because a post nobody "
                 "checked cannot be passed.")
        p.disclosed = d == "yes"
        p.v7 = parse_number(r["views_7d"], f"{at} views_7d", whole=True) if r["views_7d"] != "" else None
        p.v24 = None
        if "views_24h" in header and not (per_view and r["views_24h"] == ""):
            p.v24 = parse_number(r["views_24h"], f"{at} views_24h", whole=True)
        p.eng = parse_number(r["engagement"], f"{at} engagement", whole=True) if r["engagement"] != "" else None
        if p.v7 is not None and p.eng is None:
            fail(f"{at}: engagement is blank but views_7d is filled; give both, or leave both blank until day 7.")
        p.signups = None
        if "tracked_signups" in header and r["tracked_signups"] != "":
            p.signups = parse_number(r["tracked_signups"], f"{at} tracked_signups", whole=True)
            if p.v7 is not None and p.signups > p.v7:
                fail(f"{at}: {p.signups} tracked_signups on {p.v7} views; check that the columns are not swapped.")
        p.due = min(cap, rate * p.v7 / 1000.0) if per_view and p.v7 is not None else None
        if has_paid:
            p.paid = parse_number(r["fee"], f"{at} fee") + parse_number(r["bonus"], f"{at} bonus")
        else:
            p.paid = p.due          # None until day 7
        p.flag = None
        posts.append(p)
    STOP_NOTE[0] = ""
    return posts, has_paid, ignored


# ---------------------------------------------------------------- statistics

def _betacf(a, b, x):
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
        if abs(d * c - 1.0) < 1e-13:
            break
    return h


def t_two_sided(t, df):
    """P(|T| > t) for Student's t."""
    x = df / (df + t * t)
    a, b = df / 2.0, 0.5
    if x >= 1.0:
        return 1.0
    ln = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(ln) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln) * _betacf(b, a, 1 - x) / b


def t_quantile(alpha, df):
    lo, hi = 0.0, 1e6
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_two_sided(mid, df) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def ratio_interval(pairs, alpha=0.05):
    """Interval for sum(num) / sum(den), one (num, den) pair per independent unit.

    Works on the log of the ratio with a linearised (cluster) standard error and Student's t. Returns
    (ratio, low, high) or None when it cannot be formed."""
    k = len(pairs)
    n, d = sum(a for a, _ in pairs), sum(b for _, b in pairs)
    if k < 2 or n <= 0 or d <= 0:
        return None
    se = math.sqrt(k / (k - 1.0) * sum((a / n - b / d) ** 2 for a, b in pairs))
    w = min(700.0, t_quantile(alpha, k - 1) * se)
    r = n / d
    return r, r * math.exp(-w), r * math.exp(w)


_CUTS = {}


def rank_cut(m, n, alpha):
    """Largest k with P(U <= k - 1) <= alpha / 2, where U is the Mann-Whitney count for m posts against n; 0 if none.

    Exact while m * n is at most 20,000, by counting the arrangements; a normal approximation above that."""
    key = (min(m, n), max(m, n), alpha)
    if key in _CUTS:
        return _CUTS[key]
    m, n = key[0], key[1]
    if m * n <= 20000:
        top = m * n // 2
        ways = [1] + [0] * top
        for i in range(1, m + 1):
            for j in range(top, n + i - 1, -1):
                ways[j] -= ways[j - n - i]
            for j in range(i, top + 1):
                ways[j] += ways[j - i]
        limit = alpha / 2 * math.comb(m + n, m)
        k = total = 0
        while k <= top and total + ways[k] <= limit:
            total += ways[k]
            k += 1
    else:
        z = statistics.NormalDist().inv_cdf(1 - alpha / 2)
        k = max(0, int(math.floor(m * n / 2.0 - z * math.sqrt(m * n * (m + n + 1) / 12.0) - 0.5)) + 1)
    _CUTS[key] = k
    return k


def rank_compare(mine, rest, alpha):
    """One creator's posts against everybody else's, on log scores, by rank.

    Returns (multiple, low, high, side): how many times the rest's cost a typical post of this creator costs, its
    interval, and side 1 (dearer), -1 (cheaper) or 0. Ranks make no assumption about the shape of the costs, so
    a few posts with huge view counts cannot tilt the test. Ties count against a finding."""
    ys = sorted(rest)
    m, n = len(mine), len(ys)
    k = rank_cut(m, n, alpha)

    def pairs_up_to(t):
        return sum(n - bisect.bisect_left(ys, x - t) for x in mine)

    def quantile(j):
        lo, hi = min(mine) - ys[-1] - 1, max(mine) - ys[0] + 1
        for _ in range(60):
            mid = (lo + hi) / 2
            if pairs_up_to(mid) >= j:
                hi = mid
            else:
                lo = mid
        return math.exp(min(700.0, hi))

    mult = quantile((m * n + 1) // 2)
    if k == 0:
        return mult, None, None, 0
    at_or_below = pairs_up_to(0.0)
    at_or_above = sum(bisect.bisect_right(ys, x) for x in mine)
    side = 1 if at_or_below < k else -1 if at_or_above < k else 0
    return mult, quantile(k), quantile(m * n + 1 - k), side


def view_score(p):
    return round(math.log(p.paid / max(p.v7, 1)), 9)


def signup_score(p):
    return round(math.log(p.paid / (p.signups + 0.5)), 9)


def poisson_upper(x):
    """Upper end of the exact 95% two-sided interval for a Poisson count x."""
    def below(mu):
        term = total = math.exp(-mu)
        for i in range(1, x + 1):
            term *= mu / i
            total += term
        return total
    lo, hi = float(x), x + 10.0 * math.sqrt(x + 1) + 10
    for _ in range(100):
        mid = (lo + hi) / 2
        if below(mid) > 0.025:
            lo = mid
        else:
            hi = mid
    return hi


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def by(posts, key):
    out = {}
    for p in posts:
        out.setdefault(getattr(p, key), []).append(p)
    return out


def clusters(posts, num, den):
    return [(sum(num(p) for p in ps), sum(den(p) for p in ps)) for ps in by(posts, "creator").values()]


def cost_of(p):
    return p.paid


def kviews(p):
    return p.v7 / 1000.0


def flag_outliers(mature):
    """Mark posts whose engagement rate is far from the usual rate on the same platform. Returns notes per platform."""
    notes = []
    for plat, ps in sorted(by(mature, "platform").items()):
        test = [p for p in ps if p.v7 >= OUT_MIN_VIEWS]
        if len(test) < OUT_MIN_POSTS:
            notes.append((plat, len(test), None))
            continue
        logs = [math.log((p.eng + 0.5) / p.v7) for p in test]
        mid = median(logs)
        spread = max(0.2, 1.4826 * median([abs(x - mid) for x in logs]))
        for p, x in zip(test, logs):
            z = (x - mid) / math.sqrt(spread ** 2 + 1.0 / (p.eng + 0.5))
            if abs(z) > OUT_Z and abs(x - mid) > math.log(OUT_RATIO):
                p.flag = "low" if z < 0 else "high"
        notes.append((plat, len(test), math.exp(mid)))
    return notes


# ---------------------------------------------------------------- printing helpers

def money(x, cur):
    body = f"{abs(x):,.2f}"
    if 0 < abs(x) < 0.01:
        body = f"{abs(x):.4f}"
    return ("-" if x < 0 else "") + (cur + " " if cur else "") + body


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def plural(n, word):
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def span(iv, cur):
    return f"{money(iv[1], cur)} to {money(iv[2], cur)}"


def times(x):
    return f"{x:.2f}x" if x < 100 else f"{x:,.0f}x"


def creator_table(posts, units, measure, base, score, scale, alpha, min_posts, min_units, enough, cur, unit):
    """Rows for one measure. units(p) is what the money bought (views in thousands, or sign-ups); posts all cost > 0."""
    per = by(posts, "creator")
    print(f"| Creator | {unit.capitalize()}s | Paid | {measure} | {base} | Typical {unit} against the rest | Reading | "
          f"Flagged {unit}s |")
    print("|---|---|---|---|---|---|---|---|")

    def pooled(ps):
        u = sum(units(p) for p in ps)
        return sum(p.paid for p in ps) * scale / u if u > 0 else math.inf

    ranked = [c for c in per if len(per[c]) >= min_posts]
    for c in sorted(ranked, key=lambda c: (pooled(per[c]), c)):
        ps, rest = per[c], [p for p in posts if p.creator != c]
        mult, lo, hi, side = rank_compare([score(p) for p in ps], [score(p) for p in rest], alpha)
        mine, others = pooled(ps), pooled([p for p in rest if p.flag != "low"])
        fl = sum(1 for p in ps if p.flag)
        low = sum(1 for p in ps if p.flag == "low")
        n = sum(units(p) for p in ps)
        if not enough:
            label = "too small to read"
        elif min_units and n < min_units:
            label = f"too few {measure.lower()} to read"
        elif side and (mine > others) != (side > 0):
            label = "mixed: the typical " + unit + " and the total point different ways"
        elif side:
            label = "dearer than the rest" if side > 0 else "cheaper than the rest"
            if fl and side < 0 and not low:
                label += ", but check the flagged views first"
        else:
            label = "no clear difference"
        if low:                    # many views for little engagement: a low cost per view may not be real
            label = f"check first: views flagged on {low} of {plural(len(ps), unit)}. As reported, {label}"
        count = f"{sum(p.v7 for p in ps):,}" if not min_units else f"{n:,}"
        print(f"| {cell(c)} | {len(ps)} | {money(sum(p.paid for p in ps) * scale, cur)} | {count} | "
              f"{money(mine, cur) if mine < math.inf else 'none came in'} | {times(mult)}"
              + (f" ({times(lo)} to {times(hi)})" if lo is not None else " (no interval)") + f" | {label} | {fl} |")
    left = len(per) - len(ranked)
    if left:
        print(f"\n{plural(left, 'creator')} with fewer than {min_posts} {unit}s to compare, not ranked.")
    print()


def print_posts(ps, cols):
    print("| " + " | ".join(c for c, _ in cols) + " |")
    print("|" + "---|" * len(cols))
    for p in ps[:LIST_MAX]:
        print("| " + " | ".join(cell(f(p)) for _, f in cols) + " |")
    if len(ps) > LIST_MAX:
        print(f"\n{len(ps) - LIST_MAX} more not listed.")
    print()


# ---------------------------------------------------------------- payback

def read_payback(tracked, value, load):
    """Decide payback on posts with day-7 views and a tracked sign-up count.

    load multiplies payouts to carry --other-costs. Returns (verdict, reason, facts)."""
    cost = sum(p.paid for p in tracked) * load
    s = sum(p.signups for p in tracked)
    creators = by(tracked, "creator")
    f = {"cost": cost, "signups": s, "creators": len(creators), "posts": len(tracked), "iv": None}
    f["ratio"] = s * value / cost if cost > 0 else None
    if len(tracked) < MIN_POSTS or len(creators) < MIN_CREATORS_PAYBACK:
        return V_SMALL, (f"payback needs at least {MIN_POSTS} tracked posts from {MIN_CREATORS_PAYBACK} creators; "
                         f"there are {plural(len(tracked), 'post')} from {plural(len(creators), 'creator')}"), f
    if cost <= 0:
        return V_SMALL, "nothing was paid for the tracked posts, so there is no cost to compare", f
    if s < MIN_SIGNUPS:
        up = poisson_upper(s)
        if cost / value >= 2 * up:
            return V_NOT, (f"{plural(s, 'tracked sign-up')} came in, and break-even needs {cost / value:,.0f}, "
                           f"more than twice the {up:.1f} that chance could plausibly hide"), f
        more = f", about {math.ceil(MIN_SIGNUPS * len(tracked) / s):,} posts at this rate" if s else ""
        return V_SMALL, f"payback needs at least {MIN_SIGNUPS} tracked sign-ups{more}; there are {s}", f
    iv = ratio_interval(clusters(tracked, lambda p: p.signups * value, lambda p: p.paid * load))
    f["iv"] = iv
    r, lo, hi = iv
    good = r >= 1
    if lo <= 1 <= hi:
        return V_CLOSE, (f"the 95% interval for the return, {lo:.2f} to {hi:.2f} per 1.00 spent, includes "
                         "break-even"), f
    if (r * (1 - CLOSE_FLIP) >= 1) != good or (r * (1 + CLOSE_FLIP) >= 1) != good:
        return V_CLOSE, "a 10% change in the value of a sign-up would change the answer", f
    for name, ps in creators.items():
        c2 = cost - sum(p.paid for p in ps) * load
        s2 = s - sum(p.signups for p in ps)
        if c2 > 0 and (s2 * value / c2 >= 1) != good:
            return V_CLOSE, f"leaving out one creator, {name}, would change the answer", f
    return (V_PAYS if good else V_NOT), (f"each 1.00 spent returned {r:.2f} in sign-up value, 95% interval "
                                         f"{lo:.2f} to {hi:.2f}"), f


# ---------------------------------------------------------------- report

def report(a):
    cur = a.currency.strip()
    opt = {}
    for flag, whole in (("rate", False), ("cap_per_video", False), ("cap_per_day", False), ("signup_value", False),
                        ("budget", False), ("planned_posts", True)):
        v = getattr(a, flag)
        opt[flag] = None if v is None else parse_number(v, "--" + flag.replace("_", "-"), whole=whole, positive=True)
    other = parse_number(a.other_costs, "--other-costs")
    min_posts = parse_number(a.min_posts, "--min-posts", whole=True)
    if min_posts < 3:
        fail("--min-posts must be at least 3; fewer posts say nothing about a creator.")
    rate, cap, day_cap, value = opt["rate"], opt["cap_per_video"], opt["cap_per_day"], opt["signup_value"]
    if a.per_view and rate is None:
        fail("--per-view needs --rate, the amount paid per 1,000 views.")
    if a.per_view and cap is None:
        fail("--per-view needs --cap-per-video, the most one clip can earn. Do not run per-view pay without a cap.")
    if not a.per_view and rate is not None:
        fail("--rate only applies with --per-view.")
    if opt["planned_posts"] is not None and cap is None:
        fail("--planned-posts needs --cap-per-video, to size the largest possible bill.")
    if opt["budget"] is not None and cap is None:
        fail("--budget needs --cap-per-video, to say how many posts the budget covers.")

    posts, has_paid, ignored = read_posts(a.posts, a.per_view, rate, cap)
    known = [p for p in posts if p.paid is not None]
    spend = sum(p.paid for p in known)
    mature = [p for p in known if p.v7 is not None]
    young = [p for p in posts if p.v7 is None]
    hidden = [p for p in posts if not p.disclosed]
    if spend <= 0 and known and not hidden:       # disclosure comes first: free product needs a label too
        fail("Every post in the file cost 0, so there is no payout to read.")
    unit = "clip" if a.per_view else "post"
    msp = sum(p.paid for p in mature)
    views = sum(p.v7 for p in mature)
    n_creators = len(by(mature, "creator"))
    cpm = msp / views * 1000 if views else None
    load = 1 + other / spend if spend else 1.0
    tracked = [p for p in mature if p.signups is not None]
    any_tracked = any(p.signups is not None for p in posts)
    coverage = sum(p.paid for p in tracked) / msp if msp else 0.0
    if any_tracked and value is None and not hidden:
        fail("The file has tracked_signups, so --signup-value is needed: the gross profit you expect from one "
             "sign-up (share who pay times gross profit per payer).")
    notes = flag_outliers(mature)
    flagged = [p for p in mature if p.flag]

    # verdict
    pay = None
    if tracked and value is not None:
        pay = read_payback(tracked, value, load)
    if hidden:
        verdict = V_STOP
        why = (f"{len(hidden)} of {plural(len(posts), 'paid ' + unit)} "
               f"{'carries' if len(hidden) == 1 else 'carry'} no paid label. Get the label added or the {unit} taken "
               "down, hold new briefs until that is done, then run this again. No verdict on cost or payback is "
               "given until then; the numbers below are for the repair work.")
    elif len(mature) < MIN_POSTS or n_creators < MIN_CREATORS_VIEWS or cpm is None or cpm == 0:
        verdict = V_SMALL
        why = (f"A reading needs at least {MIN_POSTS} paid {unit}s with day-7 views, from {MIN_CREATORS_VIEWS} "
               f"creators, with some views and some spend. There are {len(mature)} from "
               f"{plural(n_creators, 'creator')}.")
    elif pay and coverage >= MIN_COVERAGE:
        verdict = pay[0]
        why = pay[1][:1].upper() + pay[1][1:] + "."
    else:
        verdict = V_VIEWS.format(money(cpm, cur))
        why = ("You know what a view cost. You do not know what it was worth. Give every creator their own link or "
               "code before the next round.")
        if any_tracked:
            why = (f"Sign-ups were tracked on {pct(coverage, 0)} of the spend, under the {pct(MIN_COVERAGE, 0)} this "
                   "script needs before it reads payback. " + why)

    print("# Creator payout read-out\n")
    first, last = min(p.date for p in posts), max(p.date for p in posts)
    print(f"{plural(len(posts), 'paid ' + unit)} by {plural(len(by(posts, 'creator')), 'creator')}, posted {first} to "
          f"{last}." + (f" Terms: {money(rate, cur)} per 1,000 views, at most {money(cap, cur)} a clip."
                        if a.per_view else ""))
    if ignored:
        print(f"\nColumns not used: {', '.join(cell(h) for h in ignored)}.")
    print(f"\n## Verdict: {verdict}\n")
    print(why + "\n")

    # disclosure
    print("## Disclosure\n")
    if hidden:
        amt = sum(p.paid for p in hidden if p.paid is not None)
        share = (f"{money(amt, cur)}, {pct(amt / spend)} of the spend" if spend else
                 "no payment on record, and free product or commission needs a label as much as a fee does")
        print(f"{len(hidden)} of {len(posts)} {'has' if len(hidden) == 1 else 'have'} no label: {share}; "
              f"{plural(len(by(hidden, 'creator')), 'creator')}.\n")
        print_posts(sorted(hidden, key=lambda p: (-(p.paid or 0), p.pid)),
                    [("Post", lambda p: p.pid), ("Creator", lambda p: p.creator), ("Platform", lambda p: p.platform),
                     ("Date", lambda p: p.date), ("Paid", lambda p: "not known yet" if p.paid is None else
                                                  money(p.paid, cur))])
    else:
        print(f"All {len(posts)} are marked as disclosed. The script trusts that column; it does not open the "
              "posts.\n")

    # spend and views
    print("## Spend and views\n")
    print("| Measure | Value |")
    print("|---|---|")
    src = "" if has_paid else " (worked out from the terms, not from payment records)"
    print(f"| Paid to creators{src} | {money(spend, cur)} |")
    if other:
        print(f"| Other programme costs (--other-costs), counted in payback only | {money(other, cur)} |")
    if young:
        ysp = [p.paid for p in young if p.paid is not None]
        extra = f", {money(sum(ysp), cur)} paid so far" if ysp else ""
        print(f"| {unit.capitalize()}s without day-7 views, left out of every line below | {len(young)}{extra} |")
    print(f"| {unit.capitalize()}s with day-7 views | {len(mature)} |")
    if mature:
        print(f"| Day-7 views | {views:,} |")
        print(f"| Views per {unit}, mean and median | {views / len(mature):,.0f} and "
              f"{median([p.v7 for p in mature]):,.0f} |")
        print(f"| Paid per {unit}, mean and median | {money(msp / len(mature), cur)} and "
              f"{money(median([p.paid for p in mature]), cur)} |")
    enough = len(mature) >= MIN_POSTS and n_creators >= MIN_CREATORS_VIEWS and bool(cpm)
    if cpm is not None:
        iv = ratio_interval(clusters(mature, cost_of, kviews)) if enough else None
        tail = f" (95% interval {span(iv, cur)}, by creator)" if iv else " (too small for an interval)"
        print(f"| Cost per 1,000 views | {money(cpm, cur)}{tail} |")
        top = sorted(mature, key=lambda p: -p.v7)
        n10 = max(1, math.ceil(len(top) / 10))
        print(f"| Share of views from the top {plural(n10, unit)} (10%) | {pct(sum(p.v7 for p in top[:n10]) / views, 0)} |")
        rest_v = views - top[0].v7
        if rest_v > 0:
            print(f"| Cost per 1,000 views without the single biggest {unit} | "
                  f"{money((msp - top[0].paid) / rest_v * 1000, cur)} |")
        clean = [p for p in mature if p.flag != "low"]
        cv = sum(p.v7 for p in clean)
        if len(clean) < len(mature) and cv:
            print(f"| Cost per 1,000 views when the views flagged below are not counted | {money(msp / cv * 1000, cur)} |")
    early = [p for p in mature if p.v24 is not None and p.v7 >= p.v24]
    if len(early) >= MIN_POSTS and sum(p.v7 for p in early):
        print(f"| Share of day-7 views that came in the first 24 hours | "
              f"{pct(sum(p.v24 for p in early) / sum(p.v7 for p in early), 0)} |")
    print()

    # per-view terms
    if a.per_view and mature:
        print("## What the cap does\n")
        print("The same clips and views under other caps. It assumes creators would have posted the same clips.\n")
        print("| Cap per clip | Bill | Cost per 1,000 views | Clips that reach the cap |")
        print("|---|---|---|---|")
        for label, c in ((f"{money(cap / 2, cur)} (half)", cap / 2), (f"{money(cap, cur)} (yours)", cap),
                         (f"{money(cap * 2, cur)} (double)", cap * 2), ("no cap", math.inf)):
            bill = sum(min(c, rate * p.v7 / 1000.0) for p in mature)
            hit = sum(1 for p in mature if rate * p.v7 / 1000.0 >= c)
            print(f"| {label} | {money(bill, cur)} | {money(bill / views * 1000, cur) if views else 'no views'} | {hit} |")
        print()
        if has_paid:
            wrong = [p for p in mature if abs(p.paid - p.due) > 0.01]
            if wrong:
                over = sum(max(0.0, p.paid - p.due) for p in wrong)
                under = sum(max(0.0, p.due - p.paid) for p in wrong)
                print(f"{plural(len(wrong), 'clip')} paid differently from the terms: {money(over, cur)} over and "
                      f"{money(under, cur)} under in total.\n")
                print_posts(sorted(wrong, key=lambda p: -abs(p.paid - p.due)),
                            [("Clip", lambda p: p.pid), ("Creator", lambda p: p.creator),
                             ("Paid", lambda p: money(p.paid, cur)), ("Due under the terms", lambda p: money(p.due, cur))])
            else:
                print("Every payment matches the terms.\n")

    # creators. Both tables share one error budget, so the 95% covers every creator named anywhere in the report.
    print("## Cost by creator\n")
    vposts = [p for p in mature if p.paid > 0]
    sposts = [p for p in tracked if p.paid > 0] if not hidden else []
    tests = [sum(1 for ps in by(q, "creator").values() if len(ps) >= min_posts) for q in (vposts, sposts)]
    if not tests[0] or len(by(vposts, "creator")) < 2:
        print(f"Too small to read: no comparison is possible until several creators have {min_posts} or more paid "
              f"{unit}s with day-7 views.\n")
    else:
        alpha = 0.05 / sum(tests)
        print(f"Creators with {min_posts} or more {unit}s that cost something. Each creator's {unit}s are compared by "
              f"rank with everyone else's (Mann-Whitney), so one runaway {unit} cannot make a creator look cheap or the "
              f"others look dear. '2.00x' means a typical {unit} costs twice what the others' do. Intervals are 95% "
              f"across all {sum(tests)} comparisons in this section at once (Bonferroni): if no creator truly differed, "
              "at most about 1 report in 20 would name anyone.\n")
        if not enough:
            print(f"No creator is named, because a reading needs {MIN_POSTS} {unit}s from {MIN_CREATORS_VIEWS} "
                  "creators.\n")
        print("### Per 1,000 views\n")
        creator_table(vposts, kviews, "Views", "Cost per 1,000", view_score, 1.0, alpha, min_posts, 0, enough, cur, unit)
        if tests[1] and len(by(sposts, "creator")) >= 2:
            print("### Per tracked sign-up\n")
            print(f"A creator needs {MIN_CREATOR_SIGNUPS} tracked sign-ups to be named."
                  + (" Paid includes a share of other costs." if other else "") + "\n")
            creator_table(sposts, lambda p: p.signups, "Sign-ups", "Cost per sign-up", signup_score, load, alpha,
                          min_posts, MIN_CREATOR_SIGNUPS, enough and len(sposts) >= MIN_POSTS, cur, unit)

    # groups
    if posts[0].group is not None:
        gs = by(mature, "group")
        print("## By group\n")
        k = max(1, len(gs))
        print(f"Intervals are 95% across the {k} group{'' if k == 1 else 's'} read at once, by creator. A group needs "
              f"{MIN_POSTS} {unit}s from {MIN_CREATORS_VIEWS} creators"
              + (f", and {MIN_SIGNUPS} tracked sign-ups for the last column" if tracked else "") + ".\n")
        print(f"| Group | {unit.capitalize()}s | Views per {unit} | Cost per 1,000 views |"
              + (" Cost per tracked sign-up |" if tracked else ""))
        print("|---|---|---|---|" + ("---|" if tracked else ""))
        ivs = {"views per " + unit: {}, "cost per 1,000 views": {}, "cost per tracked sign-up": {}}
        for g in sorted(gs):
            ps = gs[g]
            ok = len(ps) >= MIN_POSTS and len(by(ps, "creator")) >= MIN_CREATORS_VIEWS
            cells = [cell(g), str(len(ps))]
            v = ratio_interval(clusters(ps, lambda p: p.v7, lambda p: 1), 0.05 / k) if ok else None
            c = ratio_interval(clusters(ps, cost_of, kviews), 0.05 / k) if ok else None
            cells.append(f"{v[0]:,.0f} ({v[1]:,.0f} to {v[2]:,.0f})" if v else "too small to read")
            cells.append(f"{money(c[0], cur)} ({span(c, cur)})" if c else "too small to read")
            if v:
                ivs["views per " + unit][g] = v
            if c:
                ivs["cost per 1,000 views"][g] = c
            if tracked:
                ts = [p for p in ps if p.signups is not None]
                s = None
                if ok and len(by(ts, "creator")) >= MIN_CREATORS_VIEWS and sum(p.signups for p in ts) >= MIN_SIGNUPS:
                    s = ratio_interval(clusters(ts, lambda p: p.paid * load, lambda p: p.signups), 0.05 / k)
                if s:
                    ivs["cost per tracked sign-up"][g] = s
                n = sum(p.signups for p in ts)
                cells.append(f"{money(s[0], cur)} ({span(s, cur)})" if s else
                             f"too small to read ({plural(n, 'sign-up')} for "
                             f"{money(sum(p.paid for p in ts) * load, cur)})")
            print("| " + " | ".join(cells) + " |")
        print()
        said = False
        for measure, d in ivs.items():
            names = sorted(d, key=lambda g: d[g][0])
            if len(names) >= 2:
                lo, hi = names[0], names[-1]
                if d[lo][2] < d[hi][1]:
                    said = True
                    print(f"- {measure[:1].upper() + measure[1:]}: **{cell(lo)}** is clearly lower than "
                          f"**{cell(hi)}** (the intervals do not touch).")
        if not said:
            print("No clear difference between groups on any measure.")
        print()

    # outliers
    print("## Views out of line with engagement\n")
    print(f"Each {unit}'s engagement rate against the usual rate on its platform. Flagged when it is at least "
          f"{OUT_RATIO:.0f} times away and beyond {OUT_Z} robust standard deviations. A flag is a reason for a person "
          "to look, not proof of fraud and not a reason by itself to withhold pay.\n")
    for plat, n, mid in notes:
        if mid is None:
            print(f"- {cell(plat)}: too small to read ({plural(n, unit)} with {OUT_MIN_VIEWS} or more views; "
                  f"{OUT_MIN_POSTS} needed).")
        else:
            nf = sum(1 for p in mature if p.platform == plat and p.flag)
            print(f"- {cell(plat)}: usual rate {pct(mid)} over {n} {unit}s; {nf} flagged.")
    print()
    if flagged:
        print_posts(sorted(flagged, key=lambda p: (p.flag != "low", -p.v7)),
                    [(unit.capitalize(), lambda p: p.pid), ("Creator", lambda p: p.creator),
                     ("Platform", lambda p: p.platform), ("Views", lambda p: f"{p.v7:,}"),
                     ("Engagement rate", lambda p: pct(p.eng / p.v7, 2)), ("Paid", lambda p: money(p.paid, cur)),
                     ("Why", lambda p: "many views, little engagement" if p.flag == "low" else
                      "much engagement for the views")])
    fell = [p for p in mature if p.v24 is not None and p.v7 < p.v24]
    if fell:
        print(f"Views went down between 24 hours and day 7 on {plural(len(fell), unit)}, which can mean the platform "
              "removed views, or a typing error:\n")
        print_posts(sorted(fell, key=lambda p: p.v7 - p.v24),
                    [(unit.capitalize(), lambda p: p.pid), ("Creator", lambda p: p.creator),
                     ("24 hours", lambda p: f"{p.v24:,}"), ("Day 7", lambda p: f"{p.v7:,}")])

    # caps
    print("## Caps and exposure\n")
    if cap is None and day_cap is None:
        print("No caps given. Pass --cap-per-video and --cap-per-day to check payouts against them. Without a cap, one "
              "runaway post sets the size of the bill.\n")
    else:
        if cap is not None:
            over = [p for p in known if p.paid > cap + 0.005]
            tot = sum(p.paid - cap for p in over)
            print(f"- Per-video cap {money(cap, cur)}: " + (f"{plural(len(over), unit)} paid above it, by "
                  f"{money(tot, cur)} in total ({', '.join(cell(p.pid) for p in over[:LIST_MAX])}"
                  + (", and more" if len(over) > LIST_MAX else "") + ")." if over else f"no {unit} paid above it."))
        days = {}
        for p in posts:
            days.setdefault((p.creator, p.date), []).append(p)
        if day_cap is not None:
            sums = {k: sum(p.paid or 0 for p in ps) for k, ps in days.items()}
            over = sorted((k for k in sums if sums[k] > day_cap + 0.005), key=lambda k: (k[1], k[0]))
            tot = sum(sums[k] - day_cap for k in over)
            print(f"- Per-day cap {money(day_cap, cur)} for one creator's {unit}s of one date: "
                  + (f"passed on {plural(len(over), 'creator-day')}, by {money(tot, cur)} in total ("
                     + ", ".join(f"{cell(c)} on {d}" for c, d in over[:LIST_MAX])
                     + (", and more" if len(over) > LIST_MAX else "") + ")." if over else "never passed."))
        if cap is not None:
            worst = sum(min(cap * len(ps), day_cap) if day_cap is not None else cap * len(ps) for ps in days.values())
            print(f"- The most these {len(posts)} {unit}s could have cost under the caps: {money(worst, cur)}. "
                  f"Paid: {money(spend, cur)}, {pct(spend / worst, 0)} of it.")
            mean = spend / len(known) if known else 0
            if opt["planned_posts"] is not None:
                n = opt["planned_posts"]
                print(f"- Next round, {n:,} {unit}s: {money(n * mean, cur)} at this round's mean pay, {money(n * cap, cur)} "
                      f"if every one reaches the per-video cap. Have {money(n * cap, cur)} available before launch."
                      + (" That is enough only if the cap is enforced; this round's mean pay was above it."
                         if mean > cap else ""))
            if opt["budget"] is not None:
                b = opt["budget"]
                sure = int(b / cap + 1e-9)
                print(f"- A budget of {money(b, cur)} is certain to cover {plural(sure, unit)} at the cap"
                      + (f", and about {int(b / mean):,} at this round's mean pay" if mean else "")
                      + f". Accept no more than {sure:,} unless more money can be released.")
                if sure < MIN_POSTS:
                    print(f"- That is under the {MIN_POSTS} {unit}s needed to read a round. A cap of "
                          f"{money(math.floor(b / MIN_POSTS * 100) / 100, cur)} or less would cover {MIN_POSTS}. If "
                          "creators will not post for that, do not run the round.")
        print()

    # payback
    print("## Sign-ups and payback\n")
    if not any_tracked:
        print("No tracked sign-ups in the file, so the return is unknown. Views are not evidence of sign-ups.\n")
    elif not tracked:
        print("Sign-ups are tracked only on posts without day-7 views yet. Run this again after day 7.\n")
    elif msp <= 0:
        s = sum(p.signups for p in tracked)
        print(f"{plural(s, 'tracked sign-up')} on {plural(len(tracked), unit)}. No payment is on record for them, so "
              "there is no cost per sign-up to give.\n")
    else:
        s = sum(p.signups for p in tracked)
        c = sum(p.paid for p in tracked) * load
        print("| Measure | Value |")
        print("|---|---|")
        print(f"| Tracked {unit}s | {len(tracked)}, {pct(coverage, 0)} of the spend on {unit}s with day-7 views |")
        print(f"| Tracked sign-ups | {s:,} |")
        print(f"| Cost of those {unit}s" + (", with their share of other costs" if other else "") + f" | {money(c, cur)} |")
        siv = (ratio_interval(clusters(tracked, lambda p: p.paid * load, lambda p: p.signups))
               if s >= MIN_SIGNUPS and len(by(tracked, "creator")) >= MIN_CREATORS_PAYBACK else None)
        print("| Cost per tracked sign-up | " + (money(c / s, cur) if s else "none came in")
              + (f" (95% interval {span(siv, cur)}, by creator)" if siv else " (too small for an interval)") + " |")
        top = max(by(tracked, "creator").items(), key=lambda kv: sum(p.signups for p in kv[1]))
        if s:
            print(f"| Share of sign-ups from the top creator ({cell(top[0])}) | "
                  f"{pct(sum(p.signups for p in top[1]) / s, 0)} |")
        if value is not None:
            print(f"| Value of a sign-up (your input) | {money(value, cur)} |")
            if s and not hidden:
                print(f"| Returned per 1.00 spent | {s * value / c:.2f} |")
        print()
        if hidden:
            print("The payback reading is withheld while paid posts run without a label.\n")
        elif s and s >= MIN_SIGNUPS and enough:
            r = s * value / c
            print("### How the answer moves\n")
            print("| Change | Returned per 1.00 spent |")
            print("|---|---|")
            print(f"| Value of a sign-up 25% lower | {r * 0.75:.2f} |")
            print(f"| Value of a sign-up 25% higher | {r * 1.25:.2f} |")
            c2, s2 = c - sum(p.paid for p in top[1]) * load, s - sum(p.signups for p in top[1])
            if c2 > 0:
                print(f"| Without the top creator ({cell(top[0])}) | {s2 * value / c2:.2f} |")
            print(f"| One in four sign-ups would have come anyway | {r * 0.75:.2f} |")
            print()
            print(f"Break-even is a sign-up worth {money(c / s, cur)}. The answer moves in exact proportion to both the "
                  "value of a sign-up and the number tracked; they tie as the inputs that matter most, and the value "
                  "is usually the less certain of the two." +
                  (f" It would still break even if {pct(1 - 1 / r, 0)} of these sign-ups would have come anyway."
                   if r > 1 else ""))
            print()

    print("## What this does not show\n")
    print("- Whether these people would have signed up without the post. Only a holdout, or a pause, can show that.")
    print("- Sign-ups from people who saw a post and came later without the link. Tracked counts are usually low.")
    print(f"- Whether a label is clear enough, or whether the claims and footage in a {unit} are true. A person has to "
          "look.")
    print("- Whether a creator is better than another on a different platform or topic. The comparison is not "
          "like for like.")


def main():
    ap = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Read a paid creator programme: disclosure, cost per 1,000 views, caps, suspicious views, payback.",
        formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("posts", help="CSV with one row per paid post")
    ap.add_argument("--per-view", action="store_true", help="clips paid per 1,000 views with a cap per clip")
    ap.add_argument("--rate", help="with --per-view: amount paid per 1,000 views")
    ap.add_argument("--cap-per-video", help="most one post or clip can earn, fee and bonus together")
    ap.add_argument("--cap-per-day", help="most one creator can earn for posts of one date")
    ap.add_argument("--signup-value", help="gross profit expected from one sign-up; needed when tracked_signups is given")
    ap.add_argument("--other-costs", default="0", help="staff, tools, vendor fees and product sent, for the period (default 0)")
    ap.add_argument("--planned-posts", help="number of posts in the next round, to size the bill")
    ap.add_argument("--budget", help="money available for the next round")
    ap.add_argument("--min-posts", default="5", help="posts a creator needs before being compared (default 5)")
    ap.add_argument("--currency", default="", help="prefix code for money, e.g. EUR (default none)")
    report(ap.parse_args())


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
