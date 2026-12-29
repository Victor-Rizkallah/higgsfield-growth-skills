#!/usr/bin/env python3
"""Which segment carries the revenue inside a broad user base? Standard library only (Python 3.8+).

Input: a CSV with one row per user.

    user_id,segment,paid,revenue,activity,retained
    u0001,food producer,yes,54.00,31,yes
    u0002,hobby crafter,no,0,4,no

  user_id   your internal id, unique (not an email address)
  segment   what the user says they are or use the product for. Blank = not stated
  paid      yes or no (also true/false, 1/0): did they pay in the window
  revenue   what they paid in the window, net of refunds, 0 or more
  activity  one activity count in the window (projects, exports, active days)
  retained  optional. yes or no: still active at the end of the window
  asked     optional. yes or no: was this person asked the segment question. Needed when only a
            random sample of non-payers, of payers or of both was asked; each is then scaled up
  lapsed    optional. yes or no: used to pay, stopped, and paid nothing in the window (so paid is no).
            Used only to suggest interviews

    python segment_finder.py users.csv --window-days 90 --currency USD

A segment "carries" revenue only if it has enough payers, takes clearly more revenue than its
share of users, and still does so when its single largest payer is removed.
"""
import argparse
import contextlib
import csv
import io
import math
import os
import random
import re
import sys
from statistics import NormalDist, median

V_ONE = "one segment carries the revenue"
V_FEW = "two or three segments carry it together"
V_LEAD = "one segment leads: short of the line"
V_SPREAD = "revenue is spread: no segment to rebuild for"
V_SMALL = "too small to read"

MIN_USERS = 200          # users in the file
MIN_PAYERS = 30          # payers in the file
MIN_SEG_USERS = 30       # users before a segment is read at all
MIN_SEG_PAYERS = 10      # payers before a segment can be called a carrier
ONE_SHARE = 0.50         # revenue share for "one segment"
FEW_SHARE = 0.60         # joint revenue share for "two or three"
MIN_INDEX = 1.25         # revenue share divided by user share
LEAD_SHARE = 0.25        # revenue share before a segment short of the line is called a leader; the whole interval for that
                         # share must also lie above its share of users
LEAD_MARGIN = 1.25       # and still do so when it reaches a quarter further down, or the lead is too close to call
MAX_UNSTATED = 0.30      # revenue share with no stated segment (among payers asked) above which nothing is read
MAX_UNASKED = 0.10       # revenue share of one payer who was not asked above which a sample of payers is not read
MIN_LABEL_RATIO = 0.80   # labelled share of payers and of non-payers: the lower must be this much of the higher
SAMPLE_ANSWERS = 400     # non-payer answers to aim for (each share then within about 5 points)
MIN_SAMPLE = 200         # non-payer answers below which a sample is not scaled up
MIN_RET_PAYERS = 20      # payers before their retention is read
SAME_JOB = 0.90          # one label at or above this share of stated users means one job
MAX_VALUE = 1e12         # any number above this is a typing or unit error
LAPSED_PICKS = 2
RESAMPLES = 2000
SEED = 20260101
UNSTATED = "(not stated)"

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
    if abs(x) > MAX_VALUE:
        fail(f"{name} is '{s}', which is too large to be a real value (the limit is 1e12).")
    if 0 < abs(x) < 1e-9:
        fail(f"{name} is '{s}', which is too close to zero to be a real value.")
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
    elif x > 1:
        fail(f"{name} is {s}. Give a rate as a fraction (0.35) or with a percent sign (35%), not as a bare {s}.")
    if x > 1:
        fail(f"{name} is {s}; a rate cannot exceed 100%.")
    return x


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


def check_currency(text):
    s = str(text or "").strip()
    if s and not re.fullmatch(r"[A-Za-z]{2,5}", s):
        fail(f"--currency is '{s}'; give a letter code such as EUR.")
    return s.upper()


def refuse_empty_flags(a):
    for key, v in vars(a).items():
        if isinstance(v, str) and not v.strip():
            fail(f"--{key.replace('_', '-')} is empty; give it a value{'' if key == 'window_days' else ' or leave the flag out'}." if key != "users"
                 else "The file name is empty; give the path of a CSV file.")


# ---------------------------------------------------------------- data

YES, NO = ("yes", "true", "1"), ("no", "false", "0")


def parse_flag(text, name):
    s = text.strip().lower()
    if s in YES:
        return True
    if s in NO:
        return False
    fail(f"{name} is '{text}'; it must be yes or no (true/false and 1/0 also work).")


class User:
    __slots__ = ("uid", "seg", "paid", "rev", "act", "kept", "asked", "lapsed")


def read_users(path):
    header, rows, unused = load_csv(path, ["user_id", "segment", "paid", "revenue", "activity"],
                                    ["retained", "asked", "lapsed"])
    has_kept, has_asked, has_lapsed = ("retained" in header, "asked" in header, "lapsed" in header)
    users, seen, names, merged = [], {}, {}, set()
    for line, r in rows:
        u = User()
        u.uid = r["user_id"]
        if not u.uid:
            fail(f"Row {line}: user_id is blank.")
        if u.uid in seen:
            fail(f"user_id '{u.uid}' appears in rows {seen[u.uid]} and {line}; the file needs one row per user.")
        seen[u.uid] = line
        label = " ".join(r["segment"].split())
        if label:
            key = label.casefold()
            if key in names and names[key] != label:
                merged.add(names[key])
            u.seg = names.setdefault(key, label)
        else:
            u.seg = UNSTATED
        u.paid = parse_flag(r["paid"], f"Row {line} paid")
        u.rev = parse_number(r["revenue"], f"Row {line} revenue")
        if u.rev > 0 and not u.paid:
            fail(f"Row {line}: paid is no but revenue is {r['revenue']}; one of the two is wrong.")
        u.act = parse_number(r["activity"], f"Row {line} activity")
        u.kept = parse_flag(r["retained"], f"Row {line} retained") if has_kept else None
        u.asked = parse_flag(r["asked"], f"Row {line} asked") if has_asked else None
        if u.asked is False and u.seg != UNSTATED:
            fail(f"Row {line}: asked is no but segment is '{u.seg}'; one of the two is wrong.")
        u.lapsed = parse_flag(r["lapsed"], f"Row {line} lapsed") if has_lapsed else None
        if u.lapsed and u.paid:
            fail(f"Row {line}: paid and lapsed are both yes; lapsed means they stopped and paid nothing in the window, so one "
                 "of the two is wrong.")
        users.append(u)
    return users, has_kept, has_asked, has_lapsed, unused, sorted(merged)


def group(users):
    g = {}
    for u in users:
        g.setdefault(u.seg, []).append(u)
    return g


class Cover:
    """How well payers and non-payers are labelled, and the weights that scale the labels up."""

    def __init__(self, users):
        self.sampled = users[0].asked is not None
        self.n = {True: 0, False: 0}        # users
        self.asked = {True: 0, False: 0}    # users asked the question (all of them without an asked column)
        self.lab = {True: 0, False: 0}      # users with a stated segment
        for u in users:
            self.n[u.paid] += 1
            self.asked[u.paid] += u.asked is not False
            self.lab[u.paid] += u.seg != UNSTATED
        self.rate = {p: (self.lab[p] / self.asked[p] if self.asked[p] else 0.0) for p in (True, False)}
        # With an asked column each labelled person stands for n / labelled people of the same pay status.
        self.w = {p: (self.n[p] / self.lab[p] if self.sampled and self.lab[p] else 1.0) for p in (True, False)}

        self.part = self.sampled and self.asked[True] < self.n[True]     # only a sample of payers was asked
        # Revenue is split by what the payers asked say, so shares are out of the revenue of those asked.
        self.rev = sum(u.rev for u in users if u.asked is not False)

    def uneven(self):
        if not self.n[True] or not self.n[False]:
            return False
        a, b = self.rate[True], self.rate[False]
        return min(a, b) < MIN_LABEL_RATIO * max(a, b)

    def thin_sample(self):
        return self.sampled and self.lab[False] < min(MIN_SAMPLE, 0.7 * self.n[False])


# ---------------------------------------------------------------- statistics

def wilson(x, n, z):
    ph = x / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def binomial(rng, n, p):
    """Exact binomial draw by skipping between successes."""
    if p <= 0:
        return 0
    if p >= 1:
        return n
    lq, i, count = math.log(1.0 - p), 0, 0
    while True:
        i += int(math.log(1.0 - rng.random()) / lq) + 1
        if i > n:
            return count
        count += 1


def quantile(sorted_xs, q):
    pos = q * (len(sorted_xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_xs) - 1)
    return sorted_xs[lo] + (sorted_xs[hi] - sorted_xs[lo]) * (pos - lo)


def analyse(users):
    """Per-segment figures with bootstrap intervals (users resampled within each segment).

    Share of users is taken over users with a stated segment, so blanks do not shrink any segment. Share of
    revenue is taken over all revenue of the people asked, so revenue with no segment counts against every claim.
    When only a sample of payers was asked, those left out carry no information and are not counted as blanks; the
    resamples are the size of the sample, so the intervals widen with it.
    """
    cov = Cover(users)
    g = group([u for u in users if not (cov.part and u.paid and u.asked is False)])
    wp, wf = cov.w[True], cov.w[False]
    R = cov.rev
    names = sorted(g)
    stated = [s for s in names if s != UNSTATED]
    read = [s for s in stated if len(g[s]) >= MIN_SEG_USERS]
    k = max(1, len(read))
    alpha = 0.05 / k
    rng = random.Random(SEED)
    size, payers = {}, {}
    for s in names:
        payers[s] = sum(u.paid for u in g[s])
        size[s] = payers[s] * wp + (len(g[s]) - payers[s]) * wf if s != UNSTATED else float(len(g[s]))
    base = sum(size[s] for s in stated)
    lab_rev = sum(u.rev for s in stated for u in g[s]) * wp
    sims, sizes = {}, {}
    for s in names:
        pos = [u.rev for u in g[s] if u.rev > 0]
        weight = wp if s != UNSTATED else 1.0
        n = max(1, int(round(size[s] / weight)))
        p = min(1.0, len(pos) / n)
        free = len(g[s]) - payers[s]
        tot, den = [], []
        for _ in range(RESAMPLES):
            hit = binomial(rng, n, p) if pos else 0
            tot.append(sum(rng.choices(pos, k=hit)) if hit else 0.0)
            if cov.sampled and s != UNSTATED:
                # a sampled group of non-payers: its size is itself an estimate
                # (so is a sampled group of payers, whose number moves with the draw)
                paying = hit + payers[s] - len(pos) if cov.part else payers[s]
                den.append(max(1.0, paying * wp + wf * max(0.0, rng.gauss(free, math.sqrt(free + 1)))))
            else:
                den.append(size[s])
        sims[s], sizes[s] = tot, den
    totals = [sum(sims[s][b] for s in names) for b in range(RESAMPLES)]
    lab_tot = [sum(sims[s][b] for s in stated) for b in range(RESAMPLES)]
    lab_den = [sum(sizes[s][b] for s in stated) for b in range(RESAMPLES)]
    out = {}
    for s in names:
        n = len(g[s])
        rev = sum(u.rev for u in g[s])
        d = {"name": s, "n": n, "payers": payers[s], "rev": rev, "size": size[s], "rshare": rev / R if R else 0.0,
             "read": s in read, "ushare": None, "index": None}
        if s != UNSTATED:
            d["ushare"] = size[s] / base
            d["rpu"] = rev * wp / size[s]
            d["index"] = d["rpu"] / (lab_rev / base) if lab_rev else 0.0
        if d["read"]:
            xs = sorted(t * wp / m for t, m in zip(sims[s], sizes[s]))
            d["rpu_ci"] = (quantile(xs, alpha / 2), quantile(xs, 1 - alpha / 2))
            sh = sorted(a / t if t else 0.0 for a, t in zip(sims[s], totals))
            d["share_ci"] = (quantile(sh, alpha / 2), quantile(sh, 1 - alpha / 2))
            if len(stated) > 1:
                diff = sorted(a * wp / m - (t - a) * wp / max(1.0, dt - m)
                              for a, m, t, dt in zip(sims[s], sizes[s], lab_tot, lab_den))
                d["diff"] = d["rpu"] - (lab_rev - rev * wp) / (base - size[s])
                d["diff_lo"] = quantile(diff, alpha / 2)
            else:
                d["diff"] = d["diff_lo"] = 0.0
            # Wilson on the labelled people, carried through the weights (which change nothing when equal)
            lo, hi = wilson(payers[s], n, NormalDist().inv_cdf(1 - alpha / 2))
            d["pay"] = payers[s] * wp / size[s]
            d["pay_ci"] = tuple(q * wp / (q * wp + (1 - q) * wf) for q in (lo, hi))
        out[s] = d
    return out, k, alpha


def pick(cands):
    """Apply the share rules to segments that already pass the other conditions."""
    cands = sorted(cands, key=lambda d: -d["rev"])
    if cands and cands[0]["rshare"] >= ONE_SHARE and (
            len(cands) == 1 or cands[1]["rshare"] < cands[0]["rshare"] / 2):
        return V_ONE, cands[:1]
    for m in (2, 3):
        if len(cands) >= m and sum(d["rshare"] for d in cands[:m]) >= FEW_SHARE:
            return V_FEW, cands[:m]
    return V_SPREAD, []


def decide(stats):
    """Return (verdict on evidence, carriers, verdict on point figures alone, its segments)."""
    over = [d for d in stats.values() if d["read"] and d["index"] >= MIN_INDEX]
    solid = [d for d in over if d["payers"] >= MIN_SEG_PAYERS and d["diff_lo"] > 0]
    v, c = pick(solid)
    pv, pc = pick(over)
    return v, c, pv, pc


def uneven_reason(users, cov, extra=""):
    """What to do when payers and non-payers are not labelled alike."""
    a, b = cov.rate[True], cov.rate[False]
    who = "of those asked, " if cov.sampled else ""
    head = (f"Labels are uneven: {who}{pct(a)} of payers have a stated segment against {pct(b)} of non-payers. "
            f"Shares of users and pay rates by segment then reflect who was labelled, not who pays{extra}. ")
    free = cov.n[False]
    want = min(SAMPLE_ANSWERS, free)
    if a < b:
        need = math.ceil(b * cov.asked[True]) - cov.lab[True]
        if cov.part:
            return head + (f"Chase the payers who were asked until about {need:,} more have answered, then rerun; do not replace "
                           "the silent ones with new people.")
        return head + (f"Ask the payers with no segment the same question until about {need:,} more have answered, then "
                       "rerun.")
    if cov.sampled:
        return head + ("The non-payers who answered may differ from those who did not. Chase the same sample for more "
                       f"answers until the two rates are close ({pct(MIN_LABEL_RATIO * a, 0)} or more); do not replace the "
                       "silent ones with new people.")
    return head + (f"Draw {want:,} of the {free:,} non-payers at random, more if some will not answer, and ask them the "
                   f"question payers were asked, aiming for {want:,} answers. Then add an asked column (yes for everyone "
                   "who was asked, no and a blank segment for the rest) and rerun.")


def payer_name(u):
    return "" if "@" in u.uid else f" ({u.uid})"


def verdict_for(users, stats):
    """Return (verdict, carriers, reason)."""
    N = len(users)
    payers = sum(u.paid for u in users)
    R = sum(u.rev for u in users)
    cov = Cover(users)
    read = [d for d in stats.values() if d["read"]]
    if N < MIN_USERS or payers < MIN_PAYERS:
        rate = payers / N
        need = max(MIN_USERS, math.ceil(MIN_PAYERS / rate) if rate else MIN_USERS)
        return V_SMALL, [], (f"The file has {N:,} users and {payers:,} payers. At least {MIN_USERS} users and "
                             f"{MIN_PAYERS} payers are needed" +
                             (f", about {need:,} users at this pay rate." if rate else "."))
    if cov.asked[True] < MIN_PAYERS:
        return V_SMALL, [], (f"Only {cov.asked[True]:,} payers were asked what they use the product for; at least {MIN_PAYERS} "
                             "are needed.")
    if cov.part:
        t = max((u for u in users if u.asked is False), key=lambda u: u.rev)
        if t.rev > MAX_UNASKED * R:
            return V_SMALL, [], (f"One payer who was not asked{payer_name(t)} is {pct(t.rev / R)} of all revenue, so a sample "
                                 "cannot say where the revenue comes from. Ask every payer, or leave that account out of the "
                                 "file and call it on its own.")
    un = stats.get(UNSTATED)
    if un and cov.sampled and un["rshare"] > MAX_UNSTATED:
        return V_SMALL, [], (f"Payers who were asked and did not answer hold {pct(un['rshare'])} of the revenue of those asked "
                             f"(the limit is {pct(MAX_UNSTATED, 0)}). Chase the same people for answers; "
                             "do not replace the silent ones with new people.")
    if un and un["rshare"] > MAX_UNSTATED:
        return V_SMALL, [], (f"{pct(un['rshare'])} of revenue comes from users with no stated segment (the limit is "
                             f"{pct(MAX_UNSTATED, 0)}). Ask those payers what they use the product for first, and a random "
                             "sample of non-payers the same question.")
    if cov.uneven():
        return V_SMALL, [], uneven_reason(users, cov)
    if cov.thin_sample():
        return V_SMALL, [], (f"Only {cov.lab[False]:,} non-payers have a stated segment, too few to stand for all "
                             f"{cov.n[False]:,}. Aim for {min(SAMPLE_ANSWERS, cov.n[False]):,} answers from a random "
                             "sample.")
    stated = [d for d in stats.values() if d["name"] != UNSTATED]
    top_seg = max(stated, key=lambda d: d["ushare"])
    if len(read) < 2 and top_seg["ushare"] >= SAME_JOB:
        return V_SMALL, [], (("Every user with a stated segment gave" if len(stated) == 1 else
                              f"{pct(top_seg['ushare'])} of users with a stated segment gave") +
                             f" the same one ({top_seg['name']}), so there is no second segment to compare it with. If "
                             "that is the job they really share, there is no segment to find and the question is price "
                             "or retention. If the label is a plan or a broad category, recode the answers by job and "
                             "rerun.")
    if len(read) < 2:
        return V_SMALL, [], (f"Only {len(read)} stated segment(s) have {MIN_SEG_USERS} or more users, so there is "
                             "nothing to compare. Merge the answers into three to eight larger segments, or collect "
                             "more answers.")
    v, carriers, pv, pc = decide(stats)
    if v == V_SPREAD:
        thin = [d for d in stated if d["rshare"] >= 0.25 and d["payers"] < MIN_SEG_PAYERS]
        if thin:
            d = max(thin, key=lambda x: x["rev"])
            return V_SMALL, [], (f"{d['name']} brings {pct(d['rshare'])} of revenue from {d['payers']} payer(s). That is "
                                 f"a handful of accounts to talk to one by one, not a segment; {MIN_SEG_PAYERS} payers "
                                 "are needed before it is read as one.")
    if v != pv:
        weak = [d for d in pc if d not in carriers]
        d = weak[0] if weak else pc[0]
        # one payer behind the point reading is a different problem from too few users
        t = max((u for u in users if u.seg == d["name"]), key=lambda u: u.rev)
        st, _, _ = analyse([u for u in users if u is not t])
        _, _, pv2, pc2 = decide(st)
        if pv2 != pv or {x["name"] for x in pc2} != {x["name"] for x in pc}:
            left = st[d["name"]]["rshare"] if d["name"] in st else 0.0
            whose = "the revenue of the payers asked" if cov.part else "all revenue"
            return V_SMALL, [], (f"One payer decides the figures: a single payer in {d['name']}{payer_name(t)} is "
                                 f"{pct(t.rev / cov.rev)} of {whose}. With it {d['name']} has {pct(d['rshare'])} of revenue; "
                                 f"without it, {pct(left)}. That is one account to call, not a segment, and more users "
                                 "of the same kind would not change that. Read the table without its top payer.")
        gap = d["diff"] - d["diff_lo"]
        grow = (gap / d["diff"]) ** 2 if d["diff"] > 0 else 0
        need = max(math.ceil(N * grow), math.ceil(N * MIN_SEG_PAYERS / max(1, d["payers"])))
        if need <= N:
            need = 2 * N
        why = (f"it has {d['payers']} payers and {MIN_SEG_PAYERS} are needed" if d["payers"] < MIN_SEG_PAYERS else
               "the interval for its extra revenue per user reaches zero")
        return V_SMALL, [], (f"The point figures would read \"{pv}\", but the lead of {d['name']} is not clear of "
                             f"chance: {why}. About {need:,} users with the same pattern would settle it.")
    # blanks among non-payers must not decide the answer either
    for d in carriers:
        if blanks_index(d, stats, cov) < MIN_INDEX:
            return V_SMALL, [], uneven_reason(users, cov, f", and if the unlabelled non-payers were mostly {d['name']} "
                                                          "its lead would disappear")
    # one payer must not decide the answer
    tops = {}
    for d in list(carriers) + [max(stats.values(), key=lambda x: x["rev"])]:
        t = max((u for u in users if u.seg == d["name"]), key=lambda u: u.rev)
        tops[t.uid] = t
    t = max(users, key=lambda u: u.rev)
    tops[t.uid] = t
    for t in tops.values():
        rest = [u for u in users if u is not t]
        st, _, _ = analyse(rest)
        v2, c2, _, _ = decide(st)
        if v2 != v or {d["name"] for d in c2} != {d["name"] for d in carriers}:
            named = V_LEAD if v == V_SPREAD and leader_of(users, stats)[0] else v
            return V_SMALL, [], (f"With every payer counted the reading is \"{named}\", but removing one payer in "
                                 f"{t.seg}{payer_name(t)}, {pct(t.rev / R)} of all revenue in the file, changes "
                                 + (f"it to \"{v2}\"" if v2 != v else "which segments are named")
                                 + ". An answer that rests on one payer is not a finding.")
    return v, carriers, None


def blanks_index(d, stats, cov):
    """Revenue per user over the average if every excess unlabelled non-payer belonged to this segment."""
    if cov.sampled or cov.rate[True] <= cov.rate[False]:
        return d["index"]
    excess = cov.n[False] * (cov.rate[True] - cov.rate[False])
    stated = [x for x in stats.values() if x["name"] != UNSTATED]
    base, lab_rev = sum(x["size"] for x in stated), sum(x["rev"] for x in stated)
    return (d["rev"] / lab_rev) / ((d["size"] + excess) / (base + excess))


def above(d):
    """True when a segment clearly takes more of the revenue than its share of users."""
    return d["read"] and d["payers"] >= MIN_SEG_PAYERS and d["diff_lo"] > 0 and d["share_ci"][0] > d["ushare"]


def leader_of(users, stats):
    """Return (the largest segment clearly above its share of users that still falls short of the lines, or None;
    why that cannot be read, or None)."""
    def leads(d):
        return above(d) and d["rshare"] >= LEAD_SHARE

    def settled(d):
        return leads(d) and d["rshare"] - LEAD_MARGIN * (d["rshare"] - d["share_ci"][0]) > d["ushare"]
    found = [d for d in stats.values() if leads(d)]
    if not found:
        return None, None
    d = max(found, key=lambda x: x["rshare"])
    if not settled(d):
        need = math.ceil(len(users) * (LEAD_MARGIN * (d["rshare"] - d["share_ci"][0]) / (d["rshare"] - d["ushare"])) ** 2 * 1.5)
        return None, (f"{d['name']} has {pct(d['ushare'])} of users and {pct(d['rshare'])} of revenue, but the interval for that share "
                      f"starts at {pct(d['share_ci'][0])}, so close to its share of users that it is too close to call. About "
                      f"{need:,} users with the same pattern would settle it.")
    cov = Cover(users)
    if d["share_ci"][0] <= d["ushare"] * d["index"] / blanks_index(d, stats, cov):
        return None, uneven_reason(users, cov, f", and if the unlabelled non-payers were mostly {d['name']} its lead would "
                                               "disappear")
    top = max((u for u in users if u.seg == d["name"]), key=lambda u: u.rev)
    st, _, _ = analyse([u for u in users if u is not top])
    if not settled(st[d["name"]]):
        return None, (f"{d['name']} would lead with {pct(d['rshare'])} of revenue from {pct(d['ushare'])} of users, but not once "
                      f"its largest payer{payer_name(top)}, {pct(top.rev / sum(u.rev for u in users))} of all revenue in the file, "
                      "is removed. An answer that rests on one payer is not a finding.")
    return d, None


# ---------------------------------------------------------------- report

def interview_picks(users, seg, want):
    """Payers of one segment spread evenly over the revenue range, most active half first.

    Returns (picks, True if activity was used). Without enough active payers the choice is by revenue alone.
    """
    payers = [u for u in users if u.seg == seg and u.rev > 0 and not u.lapsed]
    pool = [u for u in payers if u.act > 0]
    by_activity = len(pool) >= min(want, len(payers)) and bool(pool)
    if not by_activity:
        pool = payers
    elif len(pool) > 2 * want:
        mid = median(u.act for u in pool)
        active = [u for u in pool if u.act >= mid]
        if len(active) >= want:
            pool = active
    pool.sort(key=lambda u: (u.rev, u.uid))
    if len(pool) <= want:
        return pool, by_activity
    return [pool[int((i + 0.5) * len(pool) / want)] for i in range(want)], by_activity


def spread_text(stats, lead, N):
    """The words beside the 'leads' and 'spread' verdicts."""
    big = max((d for d in stats.values() if d["read"]), key=lambda d: d["rshare"])
    if lead is None:
        text = ("No segment both takes clearly more than its share of users would predict and brings enough of the revenue. The "
                f"largest, {big['name']}, has {pct(big['ushare'])} of users and {pct(big['rshare'])} of revenue (interval "
                f"{pct(big['share_ci'][0])} to {pct(big['share_ci'][1])})")
        more = [d for d in sorted(stats.values(), key=lambda d: -d["rshare"]) if above(d)]
        if big in more:
            return text + f". That is clearly above its share of users, but under the {pct(LEAD_SHARE, 0)} needed to call it a leader."
        text += (", so it is not clearly above its share of users." if big["share_ci"][1] >= big["ushare"] else
                 ", less than its share of users would predict.")
        if more:
            text += (" Clearly above its share of users, but under the " + pct(LEAD_SHARE, 0) + " needed to call it a leader: "
                     + ", ".join(f"{d['name']} ({pct(d['rshare'])} of revenue from {pct(d['ushare'])} of users)" for d in more) + ".")
        return text
    lo, hi = lead["share_ci"]
    gap = ONE_SHARE - lead["rshare"]
    text = (f"One segment leads. **{lead['name']}** is {pct(lead['ushare'])} of users and {pct(lead['rshare'])} of revenue, and "
            f"the whole interval for that ({pct(lo)} to {pct(hi)}) is above its share of users. ")
    if lead["index"] < MIN_INDEX:
        text += (f"But its revenue per user is only {lead['index']:.2f} times the average, under the {MIN_INDEX} needed to say one "
                 "segment carries the revenue: it is large more than it is unusual. ")
    if gap > 0:
        text += f"It is {gap * 100:.1f} points short of the {pct(ONE_SHARE, 0)} needed to say one segment carries the revenue. "
    if gap <= 0:
        pass
    elif hi < ONE_SHARE:
        text += ("The whole interval is under the line, so more users of the same mix would not change the verdict. What "
                 "would settle whether to rebuild for it is interviews, and whether its share grows in the next window. ")
    elif gap < 0.01:
        text += ("It sits so close to the line that more users are unlikely to settle which side it is on; interviews and "
                 "the next window's share will tell you more. ")
    else:
        need = max(N + 1, math.ceil(N * ((hi - lo) / 2 / gap) ** 2))
        text += (f"The interval crosses the line: about {need:,} users with the same pattern, or a longer window, would "
                 "settle which side it is on. ")
    text += "Interview it first; the verdict is about the line, not a finding that the segments are alike."
    if big["name"] != lead["name"]:
        text += (f" The largest by revenue, {big['name']} ({pct(big['rshare'])}), does not take clearly more than its "
                 f"{pct(big['ushare'])} of users would predict.")
    return text


def main():
    ap = argparse.ArgumentParser(description="Find which segment carries the revenue inside a broad user base.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__,
                                 allow_abbrev=False)
    ap.add_argument("users", help="CSV: user_id, segment, paid, revenue, activity, and optionally retained, asked, lapsed")
    ap.add_argument("--window-days", required=True, help="length in days of the window that revenue and activity cover")
    ap.add_argument("--interviews", default="8", help="how many people to pick for interviews (default 8)")
    ap.add_argument("--currency", help="letter code printed before money, e.g. EUR (default none)")
    a = ap.parse_args()
    refuse_empty_flags(a)
    window = parse_whole(a.window_days, "--window-days", 1, 3660)
    want = parse_whole(a.interviews, "--interviews", 1, 200)
    cur = check_currency(a.currency)
    users, has_kept, has_asked, has_lapsed, unused, merged = read_users(a.users)
    N, R = len(users), sum(u.rev for u in users)
    if R <= 0:
        fail("No user in the file has any revenue, so there is no paying segment to find.")
    if not any(u.rev for u in users if u.asked is not False):
        fail("None of the payers marked as asked has any revenue, so the sample says nothing about where revenue comes from.")
    stats, k, alpha = analyse(users)
    verdict, carriers, reason = verdict_for(users, stats)
    g = group(users)
    cov = Cover(users)
    payers = sum(u.paid for u in users)
    lead = None
    if verdict == V_SPREAD:
        lead, reason = leader_of(users, stats)
        verdict = V_LEAD if lead else V_SMALL if reason else V_SPREAD
    level = f"{100 * (1 - alpha):.1f}%"

    print("# Segment read-out\n")
    print(f"{N:,} users, {payers:,} payers ({pct(payers / N)}), {money(R, cur)} revenue in {window} days.\n")
    print(f"## Verdict: {verdict}\n")
    if reason:
        print(reason + "\n")
    elif verdict == V_ONE:
        d = carriers[0]
        print(f"**{d['name']}** is {pct(d['ushare'])} of users and {pct(d['rshare'])} of revenue, and the reading holds "
              "with its largest payer removed.\n")
    elif verdict == V_FEW:
        names = ", ".join(f"**{d['name']}** ({pct(d['rshare'])})" for d in carriers)
        print(f"{names} together bring {pct(sum(d['rshare'] for d in carriers))} of revenue from "
              f"{pct(sum(d['ushare'] for d in carriers))} of users. Interview them separately: they may not share a "
              "job.\n")
    else:
        print(spread_text(stats, lead, N) + "\n")
        if lead and cov.part:
            print("Only a sample of payers was asked, so asking the rest is the quickest way to narrow the interval.\n")

    print("## Users against revenue\n")
    labelled = cov.lab[True] + cov.lab[False]
    if labelled == N:
        print(f"Share of users is out of all {N:,} users; every one has a stated segment.\n")
    else:
        cover = (f"{labelled:,} of {N:,} users have one: {pct(cov.lab[True] / payers)} of payers and "
                 + (f"{pct(cov.lab[False] / cov.n[False])} of non-payers" if cov.n[False] else "no non-payers in the file"))
        if cov.sampled:
            print("Share of users is an estimate for all users, scaled up from those with a stated segment, payers and "
                  f"non-payers separately. {cover}. Of those asked, {pct(cov.rate[True])} of payers and "
                  f"{pct(cov.rate[False])} of non-payers answered.\n")
        else:
            print(f"Share of users is out of users with a stated segment, not out of all users. {cover}.\n")
        if cov.part:
            print(f"Only {cov.asked[True]:,} of {payers:,} payers were asked, so shares of revenue are estimates too: out of the "
                  f"{money(cov.rev, cur)} those asked paid, {pct(cov.rev / R)} of all revenue. The Revenue column is what the "
                  "payers who answered paid, not scaled up. Asked payers who gave no segment count against every segment.\n")
        else:
            print("Share of revenue is out of all revenue, so revenue with no segment counts against every segment.\n")
    print("| Segment | Users | Share of users | Revenue | Share of revenue | Interval | Revenue per user / average | "
          "Share without its top payer |")
    print("|---|---|---|---|---|---|---|---|")
    order = sorted(stats.values(), key=lambda d: -d["rev"])
    shown = [d for d in order if d["read"] or d["name"] == UNSTATED]
    small = [d for d in order if not d["read"] and d["name"] != UNSTATED]
    for d in shown:
        top = max(u.rev for u in g[d["name"]] if u.asked is not False or not u.paid)
        wo = (d["rev"] - top) / (cov.rev - top) if cov.rev > top else 0.0
        ci = f"{pct(d['share_ci'][0])} to {pct(d['share_ci'][1])}" if d["read"] else "not read"
        blank = d["name"] == UNSTATED
        print(f"| {d['name']} | {d['n']:,} | {'not in base' if blank else pct(d['ushare'])} | {money(d['rev'], cur)} | "
              f"{pct(d['rshare'])} | {ci} | {'not read' if blank else format(d['index'], '.2f')} | {pct(wo)} |")
    if small:
        n, rv = sum(d["n"] for d in small), sum(d["rev"] for d in small)
        print(f"| {len(small)} segment(s) under {MIN_SEG_USERS} users | {n:,} | {pct(sum(d['ushare'] for d in small))} | "
              f"{money(rv, cur)} | {pct(rv / cov.rev)} | not read | not read | not read |")
    if cov.part:
        out = [u.rev for u in users if u.paid and u.asked is False]
        print(f"| (payers not asked) | {len(out):,} | not in base | {money(sum(out), cur)} | not in base | not read | not read | "
              "not read |")
    print()
    print("## Who pays, and how much\n")
    print("| Segment | Payers | Pay rate | Interval | Revenue per user | Interval | Median payer | Median activity"
          + (" | Payers retained | Interval | All users retained |" if has_kept else " |"))
    print("|---|---|---|---|---|---|---|---|" + ("---|---|---|" if has_kept else ""))
    z = NormalDist().inv_cdf(1 - alpha / 2)
    for d in shown:
        if not d["read"]:
            continue
        us = g[d["name"]]
        pays = [u.rev for u in us if u.paid]
        row = (f"| {d['name']} | {d['payers']:,} | {pct(d['pay'])} | {pct(d['pay_ci'][0])} to "
               f"{pct(d['pay_ci'][1])} | {money(d['rpu'], cur)} | {money(d['rpu_ci'][0], cur)} to "
               f"{money(d['rpu_ci'][1], cur)} | {money(median(pays), cur) if pays else 'none'} | "
               f"{median(u.act for u in us):g} |")
        if has_kept:
            kp = [u.kept for u in us if u.paid]
            if len(kp) >= MIN_RET_PAYERS:
                lo, hi = wilson(sum(kp), len(kp), z)
                row += f" {pct(sum(kp) / len(kp))} | {pct(lo)} to {pct(hi)} |"
            else:
                row += f" too few payers | needs {MIN_RET_PAYERS} |"
            row += f" {pct(sum(u.kept for u in us) / d['n'])} |"
        print(row)
    print(f"\nIntervals are {level} each, so that all {k} segments read together hold at 95% (Bonferroni). Pay rates "
          f"use Wilson; revenue uses {RESAMPLES:,} bootstrap resamples of users with a fixed seed.\n")
    if has_kept:
        print("Judge whether a segment pays and leaves on the payers column. The last column counts free users too and "
              "can look healthy while every payer leaves.\n")
    if cov.sampled:
        print("Median activity" + (" and the last column describe" if has_kept else " describes") + " the labelled people "
              "only, who include a larger share of payers than your user base does.\n")

    print("## How concentrated revenue is\n")
    revs = sorted((u.rev for u in users if u.rev > 0), reverse=True)
    ten = max(1, math.ceil(len(revs) * 0.10))
    run, half = 0.0, 0
    for x in revs:
        run += x
        half += 1
        if run >= R / 2:
            break
    top_user = max(users, key=lambda u: u.rev)
    print(f"- The largest payer ({top_user.seg}) is {pct(revs[0] / R)} of revenue.")
    print(f"- The top 10% of payers ({ten:,}) bring {pct(sum(revs[:ten]) / R)}.")
    print(f"- Half of all revenue comes from {half:,} payers.\n")

    named = carriers or ([lead] if lead else [])
    if has_kept:
        for d in named:
            inn = [u.kept for u in g[d["name"]] if u.paid]
            rest = [u.kept for u in users if u.paid and u.seg != d["name"]]
            if len(inn) < MIN_RET_PAYERS:
                print(f"Payer retention for {d['name']} is not read: {len(inn)} payers, {MIN_RET_PAYERS} needed.\n")
                continue
            a1 = sum(inn) / len(inn)
            hi = wilson(sum(inn), len(inn), 1.959964)[1]
            below = False
            if len(rest) >= MIN_RET_PAYERS:
                a2 = sum(rest) / len(rest)
                se = math.sqrt(a1 * (1 - a1) / len(inn) + a2 * (1 - a2) / len(rest))
                below = a1 + 1.959964 * se < a2
            if below or hi < 0.5:
                print(f"Warning: {d['name']} pays and leaves: {pct(a1)} of its payers are retained"
                      + (f", against {pct(a2)} of payers elsewhere" if below else ", clearly under half")
                      + ". Find out why they leave before rebuilding for them.\n")

    if named:
        print("## Who to interview\n")
        if not carriers:
            print(f"{lead['name']} leads without carrying the revenue, so these interviews are to find out whether it is "
                  "worth a rebuild, not to specify one.\n")
        if any("@" in u.uid for u in users):
            print("Not listed: user_id holds email addresses. Replace them with internal ids and run again.\n")
        else:
            ways = set()
            for d in named:
                p, act = interview_picks(users, d["name"], want)
                ways.add(act)
                print(f"- {d['name']}: {', '.join(u.uid for u in p) or 'no current payer to pick'}"
                      + ("" if act else " (chosen by revenue alone)"))
                if has_lapsed:
                    gone = sorted((u for u in g[d["name"]] if u.lapsed), key=lambda u: (-u.act, u.uid))[:LAPSED_PICKS]
                    print(f"- {d['name']}, stopped paying: {', '.join(u.uid for u in gone) or 'none with this segment'}")
            print()
            if has_lapsed:
                past = [u for u in users if u.lapsed]
                blank = sum(1 for u in past if u.seg == UNSTATED)
                short = any(sum(1 for u in g[d["name"]] if u.lapsed) < LAPSED_PICKS for d in named)
                if past:
                    print(f"The file marks {len(past):,} lapsed payer(s): {len(past) - blank:,} with a stated segment and {blank:,} "
                          "without one. Only those with one can be picked here."
                          + (" To fill the gap, ask some of the others what they used the product for, and keep those answers out "
                             "of this file: they were not part of the random sample." if short and blank and cov.sampled else
                             " To fill the gap, ask the others what they used the product for." if short and blank else "") + "\n")
                else:
                    print("The lapsed column marks nobody. Take two people who stopped paying from billing records.\n")
            if True in ways:
                print("Payers with above-median activity where there are enough, spread evenly from the smallest spender to "
                      "the largest, so the answer is not only the biggest account's.\n")
            if False in ways:
                print("Where it says chosen by revenue alone, too few payers show any activity to choose by it, so the list "
                      "runs evenly from the smallest spender to the largest. Check that the activity column is filled in "
                      "and that these people still use the product.\n")
            if not has_lapsed:
                print("No lapsed column, so people who stopped paying cannot be listed. Take two from billing records.\n")
            print("Expect to invite about three for each one who agrees (our rule of thumb).\n")

    print("## What the verdict depends on\n")
    big = max((d for d in stats.values() if d["read"]), key=lambda d: d["rshare"], default=None)
    if big is None:
        print("- No segment is large enough to read.")
    else:
        print(f"- The 50% line for one segment: {big['name']} stands at {pct(big['rshare'])}, interval "
              f"{pct(big['share_ci'][0])} to {pct(big['share_ci'][1])}."
              + (" The interval crosses the line, so whether it is just over or just under half is not settled."
                 if big["share_ci"][0] < ONE_SHARE < big["share_ci"][1] else ""))
    print(f"- Lines used (our rules of thumb): {pct(ONE_SHARE, 0)} of revenue for one segment with the next carrier under "
          f"half its size, {pct(FEW_SHARE, 0)} jointly for two or three, revenue per user at least {MIN_INDEX} times "
          f"the average, {pct(LEAD_SHARE, 0)} of revenue with the whole interval above its share of users (and a "
          f"quarter wider still, or it is too close to call) for one that leads, {MIN_SEG_PAYERS} payers, {MIN_SEG_USERS} users, and labelled shares of payers and non-payers "
          f"within {pct(1 - MIN_LABEL_RATIO, 0)} of each other.")
    if cov.sampled:
        print("- The asked column is taken at its word: that the people asked were drawn at random. If they volunteered, or were "
              "the most active, the shares are wrong.")
        print(f"- Those who were asked and did not answer: no reading is given when they hold over {pct(MAX_UNSTATED, 0)} of the "
              f"revenue of the payers asked, or when one group answers under {pct(MIN_LABEL_RATIO, 0)} as often as the other (our "
              "rules of thumb).")
    zero = sum(1 for u in users if u.paid and u.rev == 0)
    if zero:
        print(f"- {zero:,} user(s) are marked paid with no revenue in the window; they count as payers.")
    if window < 28:
        print(f"- A {window}-day window is short: monthly and annual payers can fall outside it.")
    if merged:
        print(f"- Labels that differ only in capitals were merged: {', '.join(merged)}.")
    if unused:
        print(f"- Columns not used: {', '.join(unused)}.")
    print()
    print("## What this does not show\n")
    print("- Why the segment pays, or what job it hires the product for. That is what the interviews are for.")
    print("- Whether rebuilding for the segment would grow it. These are today's users of today's product.")
    print("- How large the segment is outside your user base, or anyone who tried the product and never signed up.")
    print("- Anything about users who gave no segment, or gave the wrong one.")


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
