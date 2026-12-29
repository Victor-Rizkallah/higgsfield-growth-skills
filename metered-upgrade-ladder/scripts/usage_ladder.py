#!/usr/bin/env python3
"""Do credit packs fit, and which accounts have outgrown self-serve? Standard library only (Python 3.8+).

One CSV serves both modes: one row per account per month.

    account_id,month,plan,plan_price,allowance,units_used,on_demand_spend,domain
    a001,2026-05,Shop,49,400,455,6.75,harbourtea.example

  account_id       unique per account
  month            YYYY-MM
  plan             plan name
  plan_price       what the plan cost that account that month (all seats together)
  allowance        units included that month
  units_used       units used that month
  on_demand_spend  optional. Paid beyond the plan that month (0 if none). Without it, accounts mode can
                   list heavy use but cannot rank anyone on spend
  domain           optional. Billing domain or organisation, never an email address

    python usage_ladder.py packs usage.csv --currency USD
    python usage_ladder.py accounts usage.csv --multiple 3 --months 3 --min-spend 300 --currency USD
"""
import argparse
import contextlib
import csv
import io
import math
import os
import re
import sys
from statistics import median

V_PACKS = "packs are worth adding"
V_RARE = "the allowance is rarely reached: packs will not sell"
V_BIGGER = "packs are not worth adding: the accounts over the limit need a bigger plan"
V_NOSPEND = "spend beyond the plan is unknown: no account can be ranked on spend"
V_NONE = "no account stands out yet"
V_SMALL = "too small to read"
# accounts mode also prints "N accounts are ready for a sales conversation"

MIN_ACCOUNTS = 30         # paying accounts before packs mode reads anything
MIN_OVER_ROWS = 20        # account-months over the allowance before pack sizes are given
MIN_OVER_ACCOUNTS = 10    # from at least this many accounts
MIN_ORGS = 10             # organisations with full recent history before accounts mode reads anything
CLOSE = 0.10              # an answer that flips on a 10% move is too close to call
MIN_HISTORY = 3           # months before an account can be called an occasional or a constant over-user
CONSTANT = 0.5            # over in this share of its months or more: needs a bigger plan, not a pack
PRICE_MOVE = 0.20         # plan price changed by this much inside the window counts as a plan change
SPIKE = 1.5               # a spike is at least this many times the next highest month in the window
UNBILLED = 0.5            # extra paid under this share of what the extra units cost at plan price
MAX_VALUE = 1e12          # any number above this is a typing or unit error
FALLING = 0.70            # last month under 70% of the first month in the window counts as falling
FREE_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "msn.com", "yahoo.com",
             "icloud.com", "me.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "gmx.de", "mail.com",
             "yandex.ru", "mail.ru", "qq.com", "163.com", "zoho.com"}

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
            fail(f"--{key.replace('_', '-')} is empty; give it a value or leave the flag out." if key != "usage"
                 else "The file name is empty; give the path of a CSV file.")


# ---------------------------------------------------------------- data

class Row:
    __slots__ = ("acct", "month", "plan", "price", "allow", "used", "extra", "org")


def month_no(text, name):
    m = re.fullmatch(r"(\d{4})-(\d{2})", text, re.ASCII)
    if not m or not 1 <= int(m.group(2)) <= 12:
        fail(f"{name} is '{text}'; months must be written YYYY-MM, such as 2026-05.")
    if not 1990 <= int(m.group(1)) <= 2100:
        fail(f"{name} is '{text}'; check the year.")
    return int(m.group(1)) * 12 + int(m.group(2)) - 1


def month_name(n):
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def read_usage(path):
    req = ["account_id", "month", "plan", "plan_price", "allowance", "units_used"]
    header, raw, unused = load_csv(path, req, ["on_demand_spend", "domain"])
    has_spend, has_org = "on_demand_spend" in header, "domain" in header
    rows, seen, orgs = [], {}, {}
    for line, r in raw:
        x = Row()
        x.acct = r["account_id"]
        if not x.acct:
            fail(f"Row {line}: account_id is blank.")
        x.month = month_no(r["month"], f"Row {line} month")
        if (x.acct, x.month) in seen:
            fail(f"Account '{x.acct}' has two rows for {r['month']} (rows {seen[(x.acct, x.month)]} and {line}); "
                 "the file needs one row per account per month.")
        seen[(x.acct, x.month)] = line
        x.plan = r["plan"]
        if not x.plan:
            fail(f"Row {line}: plan is blank.")
        x.price = parse_number(r["plan_price"], f"Row {line} plan_price")
        x.allow = parse_number(r["allowance"], f"Row {line} allowance")
        if x.allow == 0:
            fail(f"Row {line}: allowance is 0. A plan with nothing included has no allowance to reach; leave those "
                 "rows out.")
        x.used = parse_number(r["units_used"], f"Row {line} units_used")
        x.extra = parse_number(r["on_demand_spend"], f"Row {line} on_demand_spend") if has_spend else 0.0
        org = r["domain"].lower() if has_org else ""
        if "@" in org:
            fail(f"Row {line}: domain is an email address. Give the part after the @ only, or an organisation name.")
        if orgs.setdefault(x.acct, org) != org:
            fail(f"Account '{x.acct}' has two different domains ('{orgs[x.acct]}' and '{org}', row {line}).")
        x.org = org
        rows.append(x)
    return rows, has_spend, has_org, unused


def part_month_note(rows):
    months = sorted({r.month for r in rows})
    if len(months) < 3:
        return None
    tot = {m: sum(r.used for r in rows if r.month == m) for m in months[-3:]}
    prev = (tot[months[-2]] + tot[months[-3]]) / 2
    if prev > 0 and tot[months[-1]] < 0.6 * prev:
        return (f"{month_name(months[-1])} holds {pct(tot[months[-1]] / prev, 0)} of the usage of the two months before "
                "it. If the month is not finished, rerun with --last-month set to the last full month.")
    return None


def cut_to(rows, last):
    if last is None:
        return rows
    n = month_no(last.strip(), "--last-month")
    kept = [r for r in rows if r.month <= n]
    if not any(r.month == n for r in kept):
        fail(f"--last-month is {last}, but the file has no rows for that month.")
    return kept


# ---------------------------------------------------------------- packs

def share_interval(per_acct):
    """Share of account-months reached, with a 95% interval that treats the account as the unit."""
    n = len(per_acct)
    M, Y = sum(m for _, m in per_acct), sum(y for y, _ in per_acct)
    r = Y / M
    if 0 < r < 1:
        var = n / (n - 1) * sum((y - r * m) ** 2 for y, m in per_acct) / (M * M)
        neff = min(float(M), r * (1 - r) / var) if var > 0 else float(M)
        neff = max(neff, 1.0)
    else:
        neff = float(n)
    z = 1.959964
    den = 1 + z * z / neff
    c = (r + z * z / (2 * neff)) / den
    h = z * math.sqrt(r * (1 - r) / neff + z * z / (4 * neff * neff)) / den
    return r, max(0.0, c - h), min(1.0, c + h)


def quantile(xs, q):
    xs = sorted(xs)
    pos = q * (len(xs) - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def round_pack(x):
    """Round up to a size that looks like a pack."""
    if x <= 1:
        return 1.0
    base = 10.0 ** math.floor(math.log10(x))
    for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * base >= x * (1 - 1e-9) and (m * base) == int(m * base):
            return m * base
    return math.ceil(x)


def rare_line(hi):
    """Lines above this read "rarely reached", with the 10% margin, rounded so the printed value is safe."""
    return math.ceil(hi / (1 - CLOSE) * 1000 - 1e-9) / 1000


def packs_line(lo):
    """Lines at or below this read "worth adding", with the 10% margin, rounded down."""
    return math.floor(lo / (1 + CLOSE) * 1000 + 1e-9) / 1000


def cmd_packs(a):
    cur = check_currency(a.currency)
    line = parse_rate(a.worth_share, "--worth-share")
    if not 0 < line < 1:
        fail("--worth-share must be above 0 and below 1.")
    qs = []
    for part in a.quantiles.split(","):
        q = parse_rate(part, "--quantiles")
        if not 0 < q < 1:
            fail("--quantiles must each lie between 0 and 1, such as 0.5,0.8,0.95.")
        qs.append(q)
    unit = parse_number(a.pack_unit_price, "--pack-unit-price", allow_zero=False) if a.pack_unit_price is not None else None
    cap = parse_whole(a.max_packs, "--max-packs", 1, 1000) if a.max_packs is not None else None
    rows, has_spend, _, unused = read_usage(a.usage)
    rows = cut_to(rows, a.last_month)
    free = [r for r in rows if r.price == 0]
    paid = [r for r in rows if r.price > 0]
    if not paid:
        fail("Every row has a plan_price of 0. Packs are sold to paying accounts; include the paid plans.")
    accts = {}
    for r in paid:
        y, m = accts.get(r.acct, (0, 0))
        accts[r.acct] = (y + (r.used >= r.allow), m + 1)
    n = len(accts)
    months = sorted({r.month for r in paid})
    reach = [r for r in paid if r.used >= r.allow]
    over = [r for r in paid if r.used > r.allow]
    exact = [r for r in reach if r.used == r.allow]
    hard_stop = len(reach) > 0 and len(exact) >= 0.5 * len(reach)
    if n >= 2:
        share, lo, hi = share_interval(list(accts.values()))
    else:
        share, lo, hi = len(reach) / len(paid), 0.0, 1.0

    # Who a pack would suit. An account over in half its months or more needs a bigger plan, not a pack.
    judged = {k: v for k, v in accts.items() if v[1] >= MIN_HISTORY}
    heavy = {k for k, (y, m) in judged.items() if y >= CONSTANT * m}
    most = len(heavy)
    now_and_then = [r for r in over if r.acct in judged and r.acct not in heavy]
    n_nat = len({r.acct for r in now_and_then})
    occ = [(0 if k in heavy else y, m) for k, (y, m) in judged.items()]
    n_occ = sum(1 for y, _ in occ if y)
    if len(occ) >= 2:
        o_share, o_lo, o_hi = share_interval(occ)
    else:
        o_share, o_lo, o_hi = 0.0, 0.0, 1.0
    sizeable = len(now_and_then) >= MIN_OVER_ROWS and n_nat >= MIN_OVER_ACCOUNTS
    can_pack = len(judged) >= MIN_ACCOUNTS and (sizeable or hard_stop)

    def settle(sh, low, high, count):
        gap = abs(sh - line)
        if gap < 0.1 * line:
            return ("It sits so close to the line that more accounts are unlikely to settle it; decide on the money "
                    "figures below.")
        need = max(math.ceil(count * ((high - low) / 2 / gap) ** 2), count + 1)
        if sh == 0:      # none seen: how many it takes for the top of the interval to drop below the line
            need = max(math.ceil(1.959964 ** 2 * (1 / (line * (1 - CLOSE)) - 1)) + 1, count + 1)
        return f"About {need:,} accounts with the same pattern would settle it."

    bigger = ""
    if most:
        bigger = (f"{most:,} of {len(judged):,} accounts with {MIN_HISTORY} months or more reach the allowance in at least "
                  "half of their months. They need a bigger plan, not a pack. ")
        if most >= 0.5 * len(judged):
            bigger += "That is most accounts, so the allowance is too small: raise it or the plan before adding packs. "
    reason = None
    if n < MIN_ACCOUNTS:
        verdict = V_SMALL
        reason = f"The file has {n} paying account(s); at least {MIN_ACCOUNTS} are needed."
    elif hi < line * (1 - CLOSE):
        verdict = V_RARE
    elif can_pack and o_lo >= line * (1 + CLOSE):
        verdict = V_PACKS
    elif most and len(judged) >= max(MIN_ACCOUNTS, 0.5 * n) and o_hi < line * (1 - CLOSE):
        verdict = V_BIGGER
    else:
        verdict = V_SMALL
        if hi < line:
            reason = (f"Too close to call: the whole interval {pct(lo)} to {pct(hi)} is under the {pct(line)} line, but by "
                      "less than 10% of it. More accounts would narrow the interval.")
        elif lo < line:
            reason = (f"The interval {pct(lo)} to {pct(hi)} covers the {pct(line)} line, so the file cannot say which side "
                      "the true share is on. " + settle(share, lo, hi, n))
        elif len(judged) < MIN_ACCOUNTS:
            reason = (f"The allowance is reached in {pct(share)} of account-months, but {len(judged) or 'no'} account(s) have "
                      f"{MIN_HISTORY} months or more, and {MIN_ACCOUNTS} are needed to tell accounts that go over now and "
                      "then (a pack) from those over every month (a bigger plan).")
        elif n_occ == 0:
            reason = (bigger + "No account reaches it only now and then, but with this few accounts the interval for that group still "
                      f"runs up to {pct(o_hi)}, against a {pct(line)} line, so the file cannot rule packs out. "
                      + settle(o_share, o_lo, o_hi, len(judged)))
        else:
            reason = (f"{bigger}The {n_occ:,} account(s) that reach it only now and then, the ones a pack suits, do so in "
                      f"{pct(o_share)} of all account-months (interval {pct(o_lo)} to {pct(o_hi)}, against a {pct(line)} "
                      "line)")
            if o_hi < line:
                reason += (". That is under the line, but by less than 10% of it: too close to call." if o_hi >= line * (1 - CLOSE) else
                           ". That is under the line, but most accounts have too short a history to be judged. Wait until at "
                           f"least half have {MIN_HISTORY} months.")
            elif o_lo < line:
                reason += (", which does not settle whether packs would matter. "
                           + settle(o_share, o_lo, o_hi, len(judged)))
            elif not can_pack:
                reason += (f". That is often enough, but {len(now_and_then)} account-months from {n_nat} account(s) are too "
                           f"few to size a pack; {MIN_OVER_ROWS} from {MIN_OVER_ACCOUNTS} are needed.")
            else:
                reason += ". That is over the line by less than 10% of it: too close to call."

    sub_rev = sum(r.price for r in paid)
    extra = sum(r.extra for r in paid)
    small = False
    first = None
    print("# Credit pack read-out\n")
    print(f"{n:,} paying accounts, {len(paid):,} account-months, {month_name(months[0])} to {month_name(months[-1])}."
          + (f" {len(free):,} rows on a free plan are left out." if free else "") + "\n")
    print(f"## Verdict: {verdict}\n")
    if reason:
        print(reason + "\n")
    elif verdict == V_PACKS:
        print(f"{n_occ:,} accounts reach their allowance now and then, the use a pack suits, in {pct(o_share)} of all "
              f"account-months. The whole interval, {pct(o_lo)} to {pct(o_hi)}, is above the {pct(line)} line.\n")
        if bigger:
            print(bigger.strip() + "\n")
    elif verdict == V_BIGGER:
        print(bigger.strip() + "\n")
        print((f"{n_occ:,} account(s) reach it only now and then, the use a pack suits, in" if n_occ else
               "No account reaches it only now and then, the use a pack suits:")
              + f" {pct(o_share)} of all account-months. The whole interval, {pct(o_lo)} to {pct(o_hi)}, is below the {pct(line)} "
              "line.\n")
    else:
        print(f"Paying accounts reach their allowance in {pct(share)} of months, and the whole interval is below the "
              f"{pct(line)} line. Few people would ever see an offer to buy more.\n")
        if bigger:
            print(bigger.strip() + "\n")

    print("## How often the allowance is reached\n")
    print("| Measure | Value |")
    print("|---|---|")
    print(f"| Account-months at or over the allowance | {len(reach):,} of {len(paid):,} ({pct(share)}) |")
    print(f"| 95% interval, counting accounts and not months as the sample | {pct(lo)} to {pct(hi)} |")
    ever = sum(1 for y, _ in accts.values() if y)
    print(f"| Accounts that reached it at least once | {ever:,} of {n:,} ({pct(ever / n)}) |")
    print(f"| Accounts that reached it in half their months or more (need a bigger plan) | {most:,} |")
    print(f"| Accounts that reached it now and then (a pack suits them) | {n_occ:,} |")
    if judged:
        print(f"| Their share of account-months, with 95% interval: what the packs verdict rests on | {pct(o_share)} "
              f"({pct(o_lo)} to {pct(o_hi)}) |")
    if n > len(judged):
        print(f"| Accounts under {MIN_HISTORY} months, not put in either group | {n - len(judged):,} |")
    if over:
        by = {}
        for r in over:
            by[r.acct] = by.get(r.acct, 0.0) + r.used - r.allow
        tot = sum(by.values())
        ratio = [r.used / r.allow for r in over]
        print(f"| Among months over it, usage against allowance: median / 90th percentile | {median(ratio):.2f}x / "
              f"{quantile(ratio, 0.9):.2f}x |")
        print(f"| Largest account's share of all units over the allowance | {pct(max(by.values()) / tot)} |")
    if has_spend:
        print(f"| On-demand spend already paid, as a share of all revenue here | {pct(extra / (sub_rev + extra))} |")
    print()
    print("| Plan | Account-months | Reached the allowance | Share |")
    print("|---|---|---|---|")
    plans = {}
    for r in paid:
        plans.setdefault(r.plan, []).append(r)
    for name in sorted(plans, key=lambda p: median(r.price for r in plans[p])):
        rs = plans[name]
        y = sum(r.used >= r.allow for r in rs)
        print(f"| {name} | {len(rs):,} | {y:,} | {pct(y / len(rs))} |")
    print()

    print("## Pack sizes and what auto-refill would have billed\n")
    if hard_stop:
        print(f"{len(exact):,} of the {len(reach):,} account-months that reached the allowance stopped exactly on it, which "
              "looks like a hard stop. The file then shows that people hit the wall, not how much more they wanted, so "
              "no pack size is read from it. Test one pack of about a quarter of the allowance and size the rest from "
              "what is bought.\n")
    elif not sizeable:
        print(f"No pack is sized. Too small to read: {len(now_and_then)} account-months from {n_nat} account(s) that go over now and then. At "
              f"least {MIN_OVER_ROWS} from {MIN_OVER_ACCOUNTS} accounts are needed to size a pack.\n")
    else:
        gaps = [r.used - r.allow for r in now_and_then]
        if most:
            print(f"Sized on the {n_nat} accounts that go over now and then ({len(gaps)} account-months). The {most} that go "
                  "over in most months are left out: their volumes would push every pack size up.\n")
        assumed = unit is None
        if assumed:
            unit = median(r.price / r.allow for r in now_and_then)
        print(f"Price per unit in a pack: {(cur + ' ') if cur else ''}{unit:.4g}"
              + (" (assumed: the median plan price per included unit among these accounts; pass "
                 "--pack-unit-price to set it)." if assumed else " (--pack-unit-price).")
              + (f" At most {cap} pack(s) a month per account." if cap else " No monthly limit on refills.") + "\n")
        print("| Units over, quantile | Units | Pack size | Pack price | Packs billed | Billed in all | As a share of plan "
              "revenue | Bought but unused | Largest month, one account |")
        print("|---|---|---|---|---|---|---|---|---|")
        packs, useful = [], []
        for q in sorted(qs):
            raw = quantile(gaps, q)
            size = round_pack(raw)
            if any(size == x for x, _ in packs):
                continue
            count, used_units, worst = 0, 0.0, 0.0
            for x in gaps:
                c = math.ceil(x / size - 1e-9)
                if cap:
                    c = min(c, cap)
                count += c
                used_units += min(x, c * size)
                worst = max(worst, c * size * unit)
            billed = count * size * unit
            packs.append((size, billed))
            if used_units >= 0.5 * count * size:
                useful.append((size, billed))
            print(f"| {pct(q, 0)} | {raw:,.0f} | {size:,.0f} | {money(size * unit, cur)} | {count:,} | {money(billed, cur)} | "
                  f"{pct(billed / sub_rev)} | {pct(1 - used_units / (count * size))} | {money(worst, cur)} |")
        print()
        dropped = [x for x, _ in packs if x not in [y for y, _ in useful]]
        if useful and dropped:
            print("Left out below, because most of the units bought would go unused: "
                  + ", ".join(f"the {x:,.0f}-unit pack" for x in dropped) + ".\n")
        packs = useful or packs
        first = packs[0]
        size, billed = first
        print("These figures bill every unit over the allowance, so they are a ceiling. People use less once extra units "
              "cost money. Billed in all, and as a share of plan revenue, if each size were the only one on sale:\n")
        print("| Share of the extra use people would pay for | " + " | ".join(f"{x:,.0f}-unit pack" for x, _ in packs) + " |")
        print("|---|" + "---|" * len(packs))
        for t in (1.0, 0.5, 0.25):
            print(f"| {pct(t, 0)} | " + " | ".join(f"{money(b * t, cur)} ({pct(b * t / sub_rev)})" for _, b in packs) + " |")
        print("\nDo not add the columns: two sizes on sale share the same extra use.\n")
        if has_spend:
            had = sum(r.extra for r in now_and_then)
            print(f"The same accounts already paid {money(had, cur)} on demand in those months. "
                  + (f"Only the amount above that is new, and the {size:,.0f}-unit pack at 25% bills less than you "
                     "already collect.\n"
                     if billed * 0.25 < had < billed else "Only the amount above that is new.\n" if had <= billed else
                     f"That is more than the {size:,.0f}-unit pack would bill even at the ceiling, so at this price it would "
                     "cut revenue. Raise the price per unit or keep on-demand billing as it is.\n"))
        if max(b for _, b in packs) * 0.5 / sub_rev < 0.02:
            small = True
            print("**The money is small.** At half of the extra use, packs would add under 2% to plan revenue.\n")
        last = {}
        for name, rs in plans.items():
            m = max(r.month for r in rs)
            now = [r for r in rs if r.month == m]
            last[name] = (median(r.price for r in now), median(r.allow for r in now))
        ladder = sorted(last.items(), key=lambda kv: kv[1])
        steps = [(p1, p2) for p1, p2 in zip(ladder, ladder[1:]) if p2[1][0] > p1[1][0]]
        if steps:
            print("When the next plan beats packs:\n")
            for (n1, (p1, a1)), (n2, (p2, a2)) in steps:
                be = (p2 - p1) / unit
                if a2 > a1 and be < a2 - a1:
                    print(f"- {n1}: past {be:,.0f} extra units a month, {n2} costs less than packs. Say so in the "
                          "refill message.")
                else:
                    print(f"- {n1}: packs at this price cost less than moving to {n2} at any usage {n2} includes, so they "
                          "would undercut the upgrade. Raise the price per unit in packs.")
            print()

    print("## What the verdict depends on\n")
    up, down = rare_line(hi), packs_line(o_lo)
    say_packs = (f"any line at or below {pct(down)} reads \"{V_PACKS}\"" if can_pack and down > 0 else
                 f"no line reads \"{V_PACKS}\" on this file")
    say_rare = f"any line above {pct(up)} reads \"{V_RARE}\"" if up < 1 else f"no line reads \"{V_RARE}\""
    big_line = rare_line(o_hi)
    if most and len(judged) >= max(MIN_ACCOUNTS, 0.5 * n) and big_line < up:
        say_rare = (f"any line above {pct(big_line)}" + (f" and up to {pct(up)}" if up < 1 else "")
                    + f" reads \"{V_BIGGER}\", ") + say_rare
    if n < MIN_ACCOUNTS:
        print(f"- The number of accounts: under {MIN_ACCOUNTS}, no line gives a reading.")
    else:
        print(f"- The {pct(line)} line is a rule of thumb, not a measured break-even (--worth-share). With the 10% margin "
              f"this script asks for, {say_packs}, {say_rare}, and the rest read \"{V_SMALL}\".")
    print("- The verdict says how often people reach the point where a pack could be offered. It does not say packs earn "
          "much" + (", and here they would not: test one pack by hand before building a refill system." if small else
                    "; read it with the billed amounts." if first else "; no pack was sized here."))
    if first:
        print("- The billed amounts depend equally on the price per unit and on how much of the extra use people would "
              "pay for. Both are assumptions until a pack is on sale.")
    note = part_month_note(rows)
    if note:
        print("- " + note)
    if unused:
        print(f"- Columns not used: {', '.join(unused)}.")
    print("\n## What this does not show\n")
    print("- Whether people would buy. Going over a soft limit for free is not the same as paying to go over it.")
    print("- Whether packs would replace upgrades. Watch the upgrade rate after launch.")
    print("- Recurring revenue. Pack sales depend on last month's usage and can stop next month; quote them apart from "
          "subscriptions.")


# ---------------------------------------------------------------- accounts

def floor_nice(x):
    if x < 10:
        return math.floor(x)
    base = 10 ** (int(math.floor(math.log10(x))) - 1)
    return math.floor(x / base + 1e-9) * base


def heavy_use_only(rows, mult, K, floor, unused):
    """accounts mode without on_demand_spend: spend is unknown, so only use can be listed."""
    end = max(r.month for r in rows)
    recent = [end - i for i in range(K - 1, -1, -1)]
    by = {}
    for r in rows:
        if r.month in recent:
            by.setdefault(r.acct, {})[r.month] = r
    full = {k: ms for k, ms in by.items() if len(ms) == K}
    heavy = sorted(((sum(r.used for r in ms.values()) / sum(r.allow for r in ms.values()), k) for k, ms in full.items()
                    if all(r.used >= mult * r.allow for r in ms.values())), key=lambda x: (-x[0], x[1]))
    print("# Accounts that have outgrown self-serve\n")
    print(f"## Verdict: {V_SMALL if len(full) < MIN_ORGS else V_NOSPEND}\n")
    if len(full) < MIN_ORGS:
        print(f"{len(full)} account(s) have a full {K} months of history up to {month_name(end)}; at least {MIN_ORGS} are needed. "
              "The file also has no on_demand_spend column, so spend beyond the plan is unknown.\n")
    else:
        print("The file has no on_demand_spend column, so what accounts pay beyond the plan is read as unknown, not as zero. The "
              "script cannot say who is ready for a sales conversation, size a commitment, or tell paid extra use from free "
              "overage. Add the column (0 where nothing was paid) to get that.\n")
        print(f"## Heavy use, from {month_name(recent[0])} to {month_name(end)}\n")
        if heavy:
            print(f"{len(heavy)} of {len(full)} accounts used at least {mult:g} times their allowance in every one of the {K} months. "
                  "Look up what they paid before contacting them.\n")
            print("| Account | Organisation | Plan | Use against allowance |")
            print("|---|---|---|---|")
            for times, k in heavy[:15]:
                r = full[k][end]
                print(f"| {k} | {r.org or 'none given'} | {r.plan} | {times:.1f}x |")
            if len(heavy) > 15:
                print(f"\n{len(heavy) - 15} more are not shown.")
            print()
        else:
            print(f"None of the {len(full)} accounts with full history used {mult:g} times its allowance in every one of the {K} "
                  "months.\n")
    print("## Assumptions in this run\n")
    print("- Accounts are read one by one, not added up by domain.")
    if floor:
        print("- --min-spend is not applied, because spend is unknown.")
    note = part_month_note(rows)
    if note:
        print("- " + note)
    if unused:
        print(f"- Columns not used: {', '.join(unused)}.")
    print("\n## What this does not show\n")
    print("- What anyone pays beyond the plan, or would pay. Heavy use is a reason to look at the account, nothing more.")


def cmd_accounts(a):
    cur = check_currency(a.currency)
    mult = parse_number(a.multiple, "--multiple")
    if mult <= 1:
        fail("--multiple must be above 1: at 1 every account that pays its plan price would be flagged.")
    K = parse_whole(a.months, "--months", 2, 36)
    floor = parse_number(a.min_spend, "--min-spend")
    disc = parse_rate(a.discount, "--discount")
    if disc >= 1:
        fail("--discount is 100%; the offer would be free.")
    rows, has_spend, has_org, unused = read_usage(a.usage)
    rows = cut_to(rows, a.last_month)
    if not has_spend:
        return heavy_use_only(rows, mult, K, floor, unused)
    end = max(r.month for r in rows)
    present = {r.month for r in rows}
    recent = [end - i for i in range(K - 1, -1, -1)]
    def add_row(table, key, name, r, own):
        g = table.setdefault(key, {"name": name, "own": own, "accts": set(), "m": {}})
        g["accts"].add(r.acct)
        p, t = g["m"].get(r.month, (0.0, 0.0))
        g["m"][r.month] = (p + r.price, t + r.price + r.extra)

    groups, singles = {}, {}
    for r in rows:
        own = bool(r.org) and r.org not in FREE_MAIL
        name = r.org if own else r.acct
        add_row(groups, (own, name), name, r, own)
        add_row(singles, r.acct, r.acct, r, own)
    free_mail = len({r.acct for r in rows if r.org in FREE_MAIL})
    full, young, unpriced, stopped, gaps = [], [], [], [], []
    for g in groups.values():
        if end not in g["m"]:
            stopped.append(g)
        elif min(g["m"]) > recent[0]:
            young.append(g)
        elif any(m not in g["m"] for m in recent):
            gaps.append(g)
        elif any(g["m"][m][0] == 0 for m in recent):
            unpriced.append(g)
        else:
            full.append(g)

    def hits(g, mm, k):
        ms = [end - i for i in range(k)]
        if any(m not in g["m"] or g["m"][m][0] == 0 for m in ms):
            return 0
        return sum(over_line(g, m, mm) for m in ms)

    def over_line(g, m, mm):
        return g["m"][m][1] >= mm * g["m"][m][0] * (1 - 1e-12) and g["m"][m][1] >= floor

    def classify(g):
        """Which group a customer with full recent history belongs to, or None if it never met the rule."""
        if any(m not in g["m"] or g["m"][m][0] == 0 for m in recent):
            return None
        t = [g["m"][m][1] for m in recent]
        price = [g["m"][m][0] for m in recent]
        hit = [over_line(g, m, mult) for m in recent]
        if all(hit):
            if t[-1] < FALLING * t[0]:
                return "falling"
            return "ready" if hits(g, mult * (1 + CLOSE), K) == K else "border"
        if not any(hit):
            return None
        if max(price) >= min(price) * (1 + PRICE_MOVE):
            return "moved"
        rising = K >= 3 and all(b >= 1.1 * x for x, b in zip(t, t[1:]))
        if hit[-1] and (hit[-2] or rising):
            return "grown"
        if hit[-1] and sum(hit) == 1:
            return "latest"
        top = max(t)
        others = sorted(t)[:-1]
        if sum(hit) == 1 and top >= SPIKE * max(others):
            return "spike"
        return "falling" if t[-1] < FALLING * t[0] else "onoff"

    # An organisation is judged as a whole and through each of its accounts, so that a colleague's larger plan
    # cannot hide one account that has outgrown its own.
    ORDER = ["ready", "border", "falling", "grown", "latest", "moved", "spike", "onoff"]
    found = {c: [] for c in ORDER}
    for g in full:
        whole = classify(g)
        rank = ORDER.index(whole) if whole else len(ORDER)
        # every account that stands higher on its own than the organisation does, not only the largest
        alone = [(c, singles[x]) for x in sorted(g["accts"]) for c in [classify(singles[x])]
                 if c and ORDER.index(c) < rank] if len(g["accts"]) > 1 else []
        for c, w in alone:
            found[c].append(dict(w, name=f"{g['name']} (account {w['name']} alone)", part=g))
        if whole and not alone:
            found[whole].append(g)
    ready, border = found["ready"], found["border"]

    # Use far above the allowance that nobody pays for. Judged per account, free plans included.
    usage = {}
    for r in rows:
        if r.month in recent:
            usage.setdefault(r.acct, {})[r.month] = r
    unbilled = []
    for acct, ms in usage.items():
        if len(ms) < K or any(ms[m].used < mult * ms[m].allow for m in recent):
            continue
        spare = sum(ms[m].used - ms[m].allow for m in recent) / K
        value = sum((ms[m].used - ms[m].allow) * ms[m].price / ms[m].allow for m in recent) / K
        extra = sum(ms[m].extra for m in recent) / K
        free_plan = any(ms[m].price == 0 for m in recent)
        if extra < UNBILLED * value or (free_plan and extra == 0):
            times = sum(ms[m].used for m in recent) / sum(ms[m].allow for m in recent)
            unbilled.append((acct, ms[end].org, times, spare, extra, None if free_plan else value))
    unbilled.sort(key=lambda x: (-x[2], x[0]))

    def low(g):
        return min(g["m"][m][1] for m in recent)

    def avg(g):
        return sum(g["m"][m][1] for m in recent) / K

    ready.sort(key=lambda g: (-low(g), g["name"]))
    missing = [m for m in recent if m not in present]
    reason = None
    if missing:
        verdict = V_SMALL
        reason = (f"The rule needs {K} months in a row up to {month_name(end)}, and the file has no rows for "
                  f"{', '.join(month_name(m) for m in missing)}.")
    elif len(full) < MIN_ORGS:
        verdict = V_SMALL
        reason = (f"{len(full)} paying organisation(s) have a full {K} months of history; at least {MIN_ORGS} are needed to "
                  "say that one stands out from the rest.")
    elif ready:
        verdict = (f"{len(ready)} accounts are ready for a sales conversation" if len(ready) > 1
                   else "1 account is ready for a sales conversation")
    else:
        verdict = V_NONE

    print("# Accounts that have outgrown self-serve\n")
    print(f"Rule: total spend (plan plus on-demand) at least {mult:g} times the plan price"
          + (f", and at least {money(floor, cur)} a month," if floor else "")
          + f" in every one of the last {K} months ({month_name(recent[0])} to {month_name(recent[-1])}).")
    print(f"{len(groups):,} organisations or single accounts in the file; {len(full):,} have the full {K} months on a paid "
          "plan.\n")
    print(f"## Verdict: {verdict}\n")
    if unbilled:
        print(f"The verdict reads spend only. {len(unbilled)} account(s) used at least {mult:g} times their allowance in "
              f"every one of the {K} months and paid little or nothing for it: see \"Unbilled use\" below.\n")
    if reason:
        print(reason + "\n")
    else:
        if ready:
            print("Each of these also clears a multiple 10% higher, so none is on the list by a hair.\n")
        elif border:
            print("Some accounts meet the rule but not a multiple 10% higher; they are listed as borderline below.\n")
        if ready:
            print("| Organisation | Accounts | " + " | ".join(month_name(m) for m in recent)
                  + " | Multiple of plan price | Commit a month | Commit a year | They pay a year after "
                  + f"{pct(disc, 0)} off |")
            print("|---|---|" + "---|" * K + "---|---|---|---|")
            for g in ready:
                c = floor_nice(low(g))
                cells = " | ".join(money(g["m"][m][1], cur) for m in recent)
                mu = sum(g["m"][m][1] for m in recent) / sum(g["m"][m][0] for m in recent)
                print(f"| {g['name']} | {len(g['accts'])} | {cells} | {mu:.1f}x | {money(c, cur)} | {money(c * 12, cur)} | "
                      f"{money(c * 12 * (1 - disc), cur)} |")
            print()
            tot = sum(floor_nice(low(g)) for g in ready) * 12
            now = sum(avg(g) for g in ready) * 12
            print(f"The commitment is the lowest of the {K} months, rounded down, so the customer would have used all of it in "
                  f"every one of them. Together: {money(tot, cur)} a year committed before the discount, against "
                  f"{money(now, cur)} a year at the recent average pace, which nobody has promised to keep up. The "
                  f"discount gives up {money(tot * disc, cur)} a year.\n")
            by_org = {}
            for g in [x for x in ready if "part" in x]:
                by_org.setdefault(g["part"]["name"], []).append(g)
            for gs in by_org.values():
                whole = gs[0]["part"]
                ids = [next(iter(g["accts"])) for g in gs]
                ratio = sum(whole["m"][m][1] for m in recent) / sum(whole["m"][m][0] for m in recent)
                print((f"{gs[0]['name']}: listed on one account's own spend." if len(gs) == 1 else
                       f"{whole['name']} (accounts {', '.join(ids[:-1])} and {ids[-1]}): {len(gs)} accounts on one domain, each listed "
                       "on its own spend.")
                      + f" {whole['name']} as a whole is at {ratio:.1f}x across {len(whole['accts'])} accounts, because other plans "
                      "there add to the plan price. "
                      + ("Talk to the organisation, starting with that account.\n" if len(gs) == 1 else
                         "Hold one conversation with the organisation about all of them, not one for each account.\n"))
        print("## Not on the list, and why\n")

        def names(gs):
            gs = sorted(gs, key=lambda g: (-avg(g), g["name"]))
            return ", ".join(g["name"] for g in gs[:8]) + (f" and {len(gs) - 8} more" if len(gs) > 8 else "")
        print("| Group | Count | Who |")
        print("|---|---|---|")
        print(f"| Borderline: meets {mult:g}x but not {mult * (1 + CLOSE):.2f}x | {len(border)} | {names(border) or 'none'} |")
        for key, label in (
                ("grown", "Growing: under the line earlier in the window, over it now, for two months or on a steady rise"),
                ("latest", "Latest month only: over the line for the first time in the window; a spike or a start"),
                ("moved", f"Changed plan: plan price moved {pct(PRICE_MOVE, 0)} or more in the window, so the multiples do not "
                          "compare"),
                ("spike", "One-off spike: one month far above the others, then back"),
                ("falling", f"Falling: last month under {pct(FALLING, 0)} of the first month in the window"),
                ("onoff", "On and off: over the line in some months, with no clear direction")):
            print(f"| {label} | {len(found[key])} | {names(found[key]) or 'none'} |")
        print(f"| Stopped: no row for {month_name(end)} (cancelled, or missing from the export) | {len(stopped)} | "
              f"{', '.join(sorted(g['name'] for g in stopped)[:8]) + (' and more' if len(stopped) > 8 else '') or 'none'} |")
        print(f"| New: under {K} months of history | {len(young)} | not judged |")
        print(f"| A month missing inside the window | {len(gaps)} | not judged |")
        print(f"| On a free plan in at least one of the months | {len(unpriced)} | no plan price to compare with |")
        print()
        if found["grown"]:
            print(f"The growing ones are the likeliest next names. Look again when they have {K} months over the line.\n")
        many = [g for g in full if len(g["accts"]) >= 3 and not any(x is g or x.get("part") is g for x in ready)]
        if many:
            print(f"Also worth a look: {names(many)} {'has' if len(many) == 1 else 'have'} three or more separate paying "
                  "accounts on one domain. That is a case for a team plan with pooled units, not for a spend commitment.\n")

        print("## How the count moves with the rule\n")

        def meets(g, mm, k):
            return 1 if hits(g, mm, k) == k else sum(hits(singles[x], mm, k) == k for x in g["accts"])
        ms = sorted({max(1.5, mult - 1), mult, mult + 1, mult + 2})
        ks = sorted({max(2, K - 1), K, K + 1})
        print("Organisations that meet each rule as a whole; where one does not, its accounts that meet it alone are counted "
              "instead (borderline and falling ones included):\n")
        print("| Multiple | " + " | ".join(f"{k} months" for k in ks) + " |")
        print("|---|" + "---|" * len(ks))
        for mm in ms:
            print(f"| {mm:g}x | " + " | ".join(str(sum(meets(g, mm, k) for g in groups.values())) for k in ks) + " |")
        print()
    if unbilled:
        print("## Unbilled use\n")
        print(f"Use at least {mult:g} times the allowance in every one of the {K} months, with extra payments under "
              f"{pct(UNBILLED, 0)} of what the extra units cost at the plan's own price per unit.\n")
        print("| Account | Organisation | Use against allowance | Units over, a month | Paid extra, a month | Extra units at "
              "plan price, a month |")
        print("|---|---|---|---|---|---|")
        for acct, org, times, spare, extra, value in unbilled[:15]:
            print(f"| {acct} | {org or 'none given'} | {times:.1f}x | {spare:,.0f} | {money(extra, cur)} | "
                  f"{'free plan, no price' if value is None else money(value, cur)} |")
        if len(unbilled) > 15:
            print(f"\n{len(unbilled) - 15} more are not shown.")
        print("\nThe last column is what the units would cost at the plan's rate, not money anyone has agreed to pay. Tell "
              "these customers about their use and offer the plan that fits before any limit or charge starts, and do "
              "not bill for past months.\n")
    print("## Assumptions in this run\n")
    print("- plan_price is the whole plan charge for the account that month, all seats included.")
    if has_org:
        print(f"- Accounts on the same domain are added together, and each account is also read on its own. {free_mail} account(s) on free-mail domains are treated as "
              "separate accounts.")
    else:
        print("- No domain column, so several accounts at one company are read as separate accounts.")
    if floor == 0:
        print("- No --min-spend given: a small plan with small extra spend can qualify. Set a floor worth a salesperson's "
              "hour.")
    note = part_month_note(rows)
    if note:
        print("- " + note)
    if unused:
        print(f"- Columns not used: {', '.join(unused)}.")
    print("\n## What this does not show\n")
    print("- That the account is a business, who holds the budget, or whether they want a contract. Heavy spend is a reason "
          "to ask, nothing more.")
    print("- Whether the spend will last. Three good months can be one client project.")
    print("- What your margin is on that usage. Check it before offering a discount.")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Size credit packs, and find accounts ready for a sales conversation.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__,
                                 allow_abbrev=False)
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("packs", help="is the allowance reached often enough to sell packs, and in what sizes",
                       allow_abbrev=False)
    p.add_argument("usage", help="CSV: one row per account per month")
    p.add_argument("--worth-share", default="0.05", help="share of paid account-months that must reach the allowance "
                   "before packs are worth building (default 0.05, a rule of thumb)")
    p.add_argument("--quantiles", default="0.5,0.8,0.95", help="quantiles of the overage to turn into pack sizes")
    p.add_argument("--pack-unit-price", help="price per unit inside a pack (default: median plan price per unit)")
    p.add_argument("--max-packs", help="most packs auto-refill may buy per account per month (default: no limit)")
    p.add_argument("--last-month", help="ignore rows after this month, YYYY-MM")
    p.add_argument("--currency", help="letter code printed before money, e.g. EUR (default none)")
    c = sub.add_parser("accounts", help="which accounts spend like a business, month after month", allow_abbrev=False)
    c.add_argument("usage", help="CSV: one row per account per month, with on_demand_spend if you have it")
    c.add_argument("--multiple", default="3", help="total spend divided by plan price that counts as heavy (default 3)")
    c.add_argument("--months", default="3", help="how many recent months in a row it must hold (default 3)")
    c.add_argument("--min-spend", default="0", help="smallest monthly total worth a call (default 0)")
    c.add_argument("--discount", default="0.10", help="discount offered for the commitment (default 0.10)")
    c.add_argument("--last-month", help="treat this month as the latest, YYYY-MM")
    c.add_argument("--currency", help="letter code printed before money, e.g. EUR (default none)")
    a = ap.parse_args()
    refuse_empty_flags(a)
    if a.cmd == "packs":
        cmd_packs(a)
    elif a.cmd == "accounts":
        cmd_accounts(a)
    else:
        fail("Give a mode: packs (size credit packs) or accounts (find accounts ready for sales). Run with --help to "
             "see the options.")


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
