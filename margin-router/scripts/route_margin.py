#!/usr/bin/env python3
"""Route each task to the cheapest supplier that holds quality, and show the margin gained.
Standard library only (Python 3.8+).

    python route_margin.py tasks.csv --tolerance 0.02 --currency EUR

INPUT, one row per task type per supplier:

    task,supplier,price,cost,quality,quality_n,share,volume
    small parcel,Northline,6.50,4.10,97.1%,2400,0.8,9000

  price      what the customer is charged per unit (not needed with --cost-only)
  cost       what you pay the supplier per unit
  quality    share of units that met your standard, 0.971 or 97.1% (a pass rate, not an average score)
  quality_n  units that pass rate was measured on
  share      part of this task's volume the supplier handles now; adds up to 1 within each task
  volume     optional: units of this task per month, the same on every row of the task

METHOD
  Within a task, the best measured supplier sets the bar. A cheaper one clears it only if the data show
  its quality is no more than the tolerance below the best, at 95% confidence shared across every
  comparison made. It is said to fall short only if the data show, at the same confidence, that the gap
  is wider than the tolerance. Anything between is too thin to route on. It must also be shown to hold
  against every supplier that carries the task today, so no volume moves away from a supplier whose own
  quality has not been measured. The gain is counted at the price customers pay today; a different price
  is a pricing decision and is reported apart.
"""
import argparse
import contextlib
import csv
import io
import math
import re
import statistics
import sys

VERDICTS = (
    "routing raises margin with quality held",
    "no cheaper supplier clears the quality bar",
    "quality data too thin to route on",
    "too close to call",
)
MIN_N = 100                # units a quality figure must rest on before it is used at all (our rule of thumb)
FLIP = 0.10                # a verdict that flips on a 10% move in an input is too close to call (our rule of thumb)
BIG_DROP = 1.0 / 3         # part of the gain lost on that move that must be said beside the verdict
STAGE = 0.10               # share of a task's volume in the first rollout stage
Z95 = 1.645                # one-sided 95%, for the rollout check
MAX_N = 10 ** 7            # a sample larger than this will not settle anything in practice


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
            if c == "price":
                fail(f"{path} has no column 'price'; add it, or run with --cost-only if units have no price of their own.")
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


def points(x):
    """A difference in pass rate, given as a fraction, in points."""
    s = f"{100 * x:.3g}"
    return f"{s} point{'' if s == '1' else 's'}"


def cell(s):
    return s.replace("|", "/")


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def signed(x, d=1):
    return f"{x * 100:+.{d}f}%"


def money(x, cur):
    a = abs(x)
    return ("-" if x < 0 else "") + (cur + " " if cur else "") + (f"{a:,.2f}" if a < 1000 else f"{a:,.0f}")


def unit_money(x, cur):
    """A price or cost per unit: small amounts keep up to four decimals."""
    s = f"{x:.4f}".rstrip("0")
    whole, dec = s.split(".")
    return money(x, cur) if x >= 1000 or len(dec) <= 2 else (cur + " " if cur else "") + s


def wilson(p, n, z):
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def shortfall_upper(best, s, z):
    """Upper limit of best quality minus this supplier's quality (Newcombe's method)."""
    _, bh = wilson(best["q"], best["n"], z)
    sl, _ = wilson(s["q"], s["n"], z)
    return best["q"] - s["q"] + math.sqrt((bh - best["q"]) ** 2 + (s["q"] - sl) ** 2)


def shortfall_lower(best, s, z):
    """Lower limit of the same difference: above the tolerance, the supplier is shown to be worse."""
    bl, _ = wilson(best["q"], best["n"], z)
    _, sh = wilson(s["q"], s["n"], z)
    return best["q"] - s["q"] - math.sqrt((best["q"] - bl) ** 2 + (sh - s["q"]) ** 2)


def n_needed(best, s, z, tol, slack=0.0):
    """Units per supplier at which the shortfall would be settled either way, if the measured rates hold.
    With slack, settled the same way at a tolerance that much tighter and that much looser."""
    n = MIN_N
    while n < MAX_N:
        b, x = dict(best, n=n), dict(s, n=n)
        if shortfall_upper(b, x, z) <= tol * (1 - slack) or shortfall_lower(b, x, z) > tol * (1 + slack):
            return n
        n = int(n * 1.05) + 1
    return None


def check_n(best, s, tol):
    """Units per supplier for the rollout check: at most 5% false alarms if the measured rates hold, and a
    real shortfall of twice the tolerance is caught 95% of the time."""
    def spread(q):
        return best["q"] * (1 - best["q"]) + q * (1 - q)
    calm = Z95 ** 2 * spread(s["q"]) / (tol - (best["q"] - s["q"])) ** 2
    catch = Z95 ** 2 * spread(max(0.0, best["q"] - 2 * tol)) / tol ** 2
    return max(MIN_N, int(math.ceil(max(calm, catch))))


def round_up(n):
    step = 10 ** max(1, len(str(n)) - 2)
    return int(math.ceil(n / step) * step)


def read_tasks(path, cost_only):
    need = ["task", "supplier", "price", "cost", "quality", "quality_n", "share"]
    if cost_only:
        need.remove("price")
    header, rows = load_csv(path, need, ["volume"] + (["price"] if cost_only else []))
    has_vol = "volume" in header
    tasks, spelling = {}, {}
    for i, r in rows:
        t = parse_label(r["task"], f"Row {i} task")
        s = parse_label(r["supplier"], f"Row {i} supplier")
        for kind, x in (("task", t), ("supplier", s)):
            if spelling.setdefault((kind, x.lower()), x) != x:
                fail(f"Row {i}: {kind} '{x}' and '{spelling[(kind, x.lower())]}' differ only in capitals. Use one spelling.")
        # with --cost-only a price column may be there, but it is not read
        d = {"s": s, "price": 0.0 if cost_only else parse_number(r["price"], f"Row {i} price"), "cost": parse_number(r["cost"], f"Row {i} cost"),
             "q": parse_rate(r["quality"], f"Row {i} quality"), "n": parse_count(r["quality_n"], f"Row {i} quality_n"),
             "share": parse_rate(r["share"], f"Row {i} share")}
        if d["price"] == 0 and not cost_only:
            fail(f"Row {i}: price is 0, so there is no margin to compute. If the unit is bundled into a subscription, run "
                 "with --cost-only, or enter the part of the subscription you allocate to one unit.")
        task = tasks.setdefault(t, {"name": t, "rows": [], "vol": None})
        if any(x["s"] == s for x in task["rows"]):
            fail(f"Row {i}: supplier '{s}' appears twice for task '{t}'.")
        if has_vol:
            v = parse_number(r["volume"], f"Row {i} volume")
            if v == 0:
                fail(f"Row {i}: volume is 0. Leave out tasks nobody uses.")
            if task["vol"] not in (None, v):
                fail(f"Row {i}: task '{t}' has two different volumes ({task['vol']:g} and {v:g}). Give the task's total on "
                     "every row.")
            task["vol"] = v
        else:
            task["vol"] = 1.0
        task["rows"].append(d)
    for t in tasks.values():
        tot = sum(x["share"] for x in t["rows"])
        if abs(tot - 1) > 0.01:
            fail(f"Shares for task '{t['name']}' add up to {tot:.3g}, not 1. Include every supplier that handles it now.")
        for x in t["rows"]:
            x["share"] /= tot
    return list(tasks.values()), has_vol


def route(tasks, tol, cost_up=1.0):
    """Decide each task. cost_up multiplies the cost of whichever supplier is chosen (a stress test).
    Customers keep paying what they pay today, so routing gains only what it saves in cost."""
    plans, m, waiting = [], 0, 0
    for t in tasks:
        rows = t["rows"]
        p = {"t": t, "cost": sum(x["share"] * x["cost"] for x in rows),
             "rev": sum(x["share"] * x["price"] for x in rows), "pick": None}
        solid = [x for x in rows if x["n"] >= MIN_N]
        p["best"] = max(solid, key=lambda x: (x["q"], x["n"])) if solid else None
        p["cands"] = sorted([x for x in rows if x["cost"] < p["cost"] - 1e-9], key=lambda x: (x["cost"], x["s"]))
        # each candidate is tested against the best OTHER measured supplier, so a supplier that looks best on
        # a small sample still has to prove it
        for x in p["cands"]:
            others = [y for y in solid if y is not x]
            x["bar"] = max(others, key=lambda y: (y["q"], y["n"])) if others else None
            # and it must hold against each supplier it would take volume from: one that is not measured blocks it
            x["block"] = [y for y in rows if y is not x and y["share"] > 0 and y["n"] < MIN_N]
            x["from"] = [y for y in others if y["share"] > 0]
            ready = x["bar"] is not None and x["n"] >= MIN_N
            m += ready and not x["block"]
            waiting += x["n"] >= MIN_N and bool(x["block"])
        plans.append(p)
    z = statistics.NormalDist().inv_cdf(1 - 0.05 / max(1, m))
    for p in plans:
        p["thin"], p["short"], p["hold"] = [], [], []
        for x in p["cands"]:
            if x["block"] or x["bar"] is None or x["n"] < MIN_N:
                p["thin"].append(x)
                continue
            # the reference it does worst against: the best other supplier, or one it would take volume from
            x["ref"] = max([x["bar"]] + x["from"], key=lambda y: shortfall_upper(y, x, z))
            if shortfall_upper(x["ref"], x, z) <= tol:
                p["hold"].append(x)
                if p["pick"] is None:
                    p["pick"] = x
            elif shortfall_lower(x["bar"], x, z) > tol:
                p["short"].append(x)
            else:
                p["thin"].append(x)
        k = p["pick"]
        # thin suppliers only matter where they would beat what is chosen
        if k is not None:
            p["thin"] = [x for x in p["thin"] if x["cost"] < k["cost"] - 1e-9]
        p["new_cost"] = p["cost"] if k is None else k["cost"] * cost_up
    rev = sum(p["t"]["vol"] * p["rev"] for p in plans)
    cost0 = sum(p["t"]["vol"] * p["cost"] for p in plans)
    cost1 = sum(p["t"]["vol"] * p["new_cost"] for p in plans)
    out = {"plans": plans, "z": z, "m": m, "z_all": statistics.NormalDist().inv_cdf(1 - 0.05 / max(1, m + waiting)), "rev": rev, "cost0": cost0, "cost1": cost1, "gain": cost0 - cost1,
           "moved": [p for p in plans if p["pick"] is not None], "thin": [p for p in plans if p["thin"]]}
    if out["moved"]:
        out["verdict"] = VERDICTS[0] if out["gain"] > 0 else VERDICTS[3]
    elif out["thin"]:
        out["verdict"] = VERDICTS[2]
    else:
        out["verdict"] = VERDICTS[1]
    return out


def standing(p, x):
    """How a cheaper supplier reads in one run: holds, short or thin."""
    return "holds" if any(x is y for y in p["hold"]) else "short" if any(x is y for y in p["short"]) else "thin"


def edges(runs, i):
    """Cheaper suppliers of task i that read differently at a tolerance 10% tighter or looser, and that matter to
    where the task goes in one of those runs."""
    picks = [q["plans"][i]["pick"] for q in runs]
    limit = None if any(k is None for k in picks) else max(k["cost"] for k in picks)
    return [x for x in runs[0]["plans"][i]["cands"] if len({standing(q["plans"][i], x) for q in runs}) > 1
            and (limit is None or x["cost"] <= limit + 1e-9)]


def saving(p):
    return p["t"]["vol"] * (p["cost"] - p["new_cost"])


def below_bar(plans, tol):
    """Suppliers in use, in tasks that are not being moved, that the data show to be worse than the best by
    more than the tolerance. Returns (plan, supplier, least gap, cheapest supplier shown to hold)."""
    m = sum(1 for p in plans for x in p["t"]["rows"] if p["best"] is not None and x is not p["best"] and x["n"] >= MIN_N)
    z = statistics.NormalDist().inv_cdf(1 - 0.05 / max(1, m))
    out = []
    for p in plans:
        b = p["best"]
        if b is None or p["pick"] is not None:
            continue
        holds = [x for x in p["t"]["rows"] if x is b or (x["n"] >= MIN_N and shortfall_upper(b, x, z) <= tol)]
        for x in p["t"]["rows"]:
            if x["share"] > 0 and x["n"] >= MIN_N and x is not b and shortfall_lower(b, x, z) > tol:
                out.append((p, x, shortfall_lower(b, x, z), min(holds, key=lambda y: (y["cost"], -y["q"]))))
    return out


def main():
    ap = argparse.ArgumentParser(description="Route each task to the cheapest supplier that holds quality.",
                                 allow_abbrev=False)
    ap.add_argument("tasks", help="CSV with task, supplier, price, cost, quality, quality_n, share and optionally volume")
    ap.add_argument("--tolerance", default="0.02", help="how far below the best supplier's pass rate is acceptable, "
                    "as a difference in pass rate (default 0.02, that is 2 points)")
    ap.add_argument("--currency", help="prefix code for money, e.g. EUR (default none)")
    ap.add_argument("--cost-only", action="store_true", help="for units with no price of their own, such as those bundled "
                    "into a subscription: compare cost only; the price column may be left out and is not read")
    a = ap.parse_args()
    tol = parse_rate(a.tolerance, "--tolerance")
    if not 0 < tol <= 0.25:
        fail(f"--tolerance is {a.tolerance}; use more than 0 and at most 0.25 (25 points). No amount of data can prove "
             "two suppliers exactly equal.")
    cur = (a.currency or "").strip()
    if a.currency is not None and not cur:
        fail("--currency is empty; give it a value or leave the flag out.")
    priced = not a.cost_only
    tasks, has_vol = read_tasks(a.tasks, a.cost_only)
    r = route(tasks, tol)
    base = r["verdict"]
    tight, loose = route(tasks, tol * (1 - FLIP)), route(tasks, tol * (1 + FLIP))
    flips = [f"a tolerance of {100 * tol * f:.2f} points" for f, q in ((1 - FLIP, tight), (1 + FLIP, loose)) if q["verdict"] != base]
    for i, p in enumerate(r["plans"]):
        p["edge"] = edges((r, tight, loose), i)
    if route(tasks, tol, cost_up=1 + FLIP)["verdict"] != base:
        flips.append("the chosen suppliers' costs 10% higher")
        firm = True
    else:
        firm = False
    verdict = VERDICTS[3] if flips else base
    # single tasks can hang on the tolerance even when the verdict does not
    shaky = [p for p, q in zip(r["plans"], tight["plans"]) if saving(p) - saving(q) > 1e-9]
    lost = (r["gain"] - tight["gain"]) / r["gain"] if r["gain"] > 0 else 0.0
    names = ", ".join(cell(p["t"]["name"]) for p in shaky)
    if base == VERDICTS[0] and not flips and lost >= BIG_DROP:
        verdict += f", but {pct(lost, 0)} of the gain is too close to call ({names})"
    # route() stores each comparison on the shared rows; the runs above use the same bars, so they still hold

    unit = " per month" if has_vol else " (one unit of each task)"
    print("# Margin routing\n")
    print(f"{plural(len(tasks), 'task')}, {plural(sum(len(t['rows']) for t in tasks), 'supplier row')}, tolerance {points(tol)} of pass "
          "rate below the best supplier."
          + ("" if has_vol else " No volume column: every task is given equal weight, which is an assumption.")
          + ("" if priced else " Cost only: no price is read, so margin is not shown.") + "\n")
    worse = below_bar(r["plans"], tol)
    if worse:
        print("## Read first: quality is being given up now\n")
        for p, x, gap, y in worse:
            b, vol = p["best"], p["t"]["vol"] * x["share"]

            def move(to):
                d = vol * (to["cost"] - x["cost"])
                return f"would cost {money(d, cur)}{unit}" if d > 1e-9 else \
                    f"would save {money(-d, cur)}{unit}" if d < -1e-9 else "would cost nothing extra"
            line = (f"- {cell(p['t']['name'])}: {cell(x['s'])} handles {pct(x['share'], 0)} now at {pct(x['q'])}, against "
                    f"{pct(b['q'])} for {cell(b['s'])}. The gap is at least {100 * gap:.1f} points, more than the tolerance. "
                    f"Moving that share to {cell(b['s'])} {move(b)}")
            if y is not b:
                line += (f"; to {cell(y['s'])} ({pct(y['q'])}), the cheapest supplier shown to be within the tolerance, it "
                         f"{move(y)}")
            print(line + (", at the price customers pay today." if priced else "."))
        one = len({id(w[0]) for w in worse}) == 1
        print(f"\nSettle this before any saving: the present {'margin' if priced else 'cost'} on "
              + ("this task" if one else "these tasks") + " is bought with quality. The "
              "verdict below is only about moving to cheaper suppliers.\n")
    print(f"## Verdict: {verdict}\n")
    if flips:
        print(f"At the inputs given it reads \"{base}\", but that changes with {' and with '.join(flips)}."
              + (" Get a firm price from the chosen suppliers before deciding." if firm else "")
              + (" The section \"What would settle it\" gives the sample to collect." if any(p["edge"] for p in r["plans"])
                 else "") + "\n")
    elif base == VERDICTS[3]:
        print("The chosen suppliers do not save anything in total.\n")
    if r["moved"] and shaky:
        print(f"At a tolerance of {100 * tol * (1 - FLIP):.2f} points instead of {100 * tol:.2f}, the gain falls from "
              f"{money(r['gain'], cur)} to {money(tight['gain'], cur)}, because of {names}. Measure more units there before "
              "counting on it: \"What would settle it\" says how many.\n")
    follows = [cell(p["t"]["name"]) for p in r["moved"]
               if priced and saving(p) + p["t"]["vol"] * (p["pick"]["price"] - p["rev"]) < -1e-9]
    if follows:
        print(f"That is at the price customers pay today. If the price drops to the new supplier's listed price, the move loses "
              f"money on {', '.join(follows)}: read \"Price changes\" first.\n")
    stuck = [p for p in r["thin"] if any(x["block"] for x in p["thin"])]
    if r["moved"] and stuck:
        print(f"This says nothing about {', '.join(cell(p['t']['name']) for p in stuck)}: the supplier doing that work today is "
              "not measured well enough, so nothing moves there. Measure it first.\n")
    print("| | Now | Routed |")
    print("|---|---|---|")
    if priced:
        print(f"| Blended margin | {pct(1 - r['cost0'] / r['rev'])} | {pct(1 - r['cost1'] / r['rev'])} |")
        print(f"| Gross profit{unit} | {money(r['rev'] - r['cost0'], cur)} | {money(r['rev'] - r['cost1'], cur)} |")
    else:
        print(f"| Cost{unit} | {money(r['cost0'], cur)} | {money(r['cost1'], cur)} |")
    print()
    if r["moved"]:
        what = (f"{100 * r['gain'] / r['rev']:+.1f} points of margin, {money(r['gain'], cur)} gross profit{unit}" if priced
                else f"{money(r['gain'], cur)} less cost{unit}")
        print(f"{len(r['moved'])} of {plural(len(tasks), 'task')} can move. Gain: {what}, if all of each moved task's volume goes to "
              "the chosen supplier" + (" and customers keep paying today's price" if priced else "") + ".\n")
    elif base == VERDICTS[2]:
        print("Nothing is routed. There are cheaper suppliers, but too little quality data to say whether they hold up."
              + (f" Measure the current supplier first in {', '.join(cell(p['t']['name']) for p in stuck)}: until its own "
                 "quality is known, nobody can say that a move holds it." if stuck else "") + "\n")
    else:
        print("Nothing is routed.\n")

    # a different price is the user's decision, not a routing gain
    notes = []
    for p in r["plans"]:
        k = p["pick"]
        for x in p["t"]["rows"] if priced else []:
            diff = p["t"]["vol"] * (x["price"] - p["rev"])
            nm = f"{cell(p['t']['name'])}, {cell(x['s'])}"
            if x is k and abs(x["price"] - p["rev"]) > 1e-9:
                net = saving(p) + diff
                notes.append(f"{nm}: listed at {unit_money(x['price'], cur)} a unit; customers pay {unit_money(p['rev'], cur)} on average "
                             f"now. Charging the listed price would change gross profit by {money(diff, cur)}{unit}, so with "
                             f"the saving the task would {'gain' if net >= 0 else 'lose'} {money(abs(net), cur)}."
                             + (" Where the customer chose or was sold a supplier, the lower price should follow the switch, "
                                "and this is the figure to use." if diff < 0 else ""))
            elif k is None and x["cost"] >= p["cost"] - 1e-9 and x["price"] - x["cost"] > p["rev"] - p["cost"] + 1e-9:
                notes.append(f"{nm}: costs {unit_money(x['cost'], cur)} a unit against {unit_money(p['cost'], cur)} now, so moving to it "
                             f"saves nothing. It earns more only because it is listed at {unit_money(x['price'], cur)} against "
                             f"{unit_money(p['rev'], cur)} paid now: a price rise worth up to "
                             f"{money(p['t']['vol'] * (x['price'] - x['cost'] - p['rev'] + p['cost']), cur)}{unit} if nobody "
                             "leaves over it.")
    if notes:
        print("## Price changes, not counted above\n")
        for n in notes:
            print("- " + n)
        print("\nWhat to charge is a pricing decision. It is not a gain from routing and does not affect the verdict.\n")

    print("## By task\n")
    mg = (" Margin now |", " Margin after |") if priced else (" Cost per unit now |", " Cost per unit after |")
    print(f"| Task | Volume |{mg[0]} Best quality | Decision |{mg[1]} Quality shortfall at worst |")
    print("|---|---|---|---|---|---|---|")
    bad = {id(w[0]) for w in worse}
    for p in r["plans"]:
        b, k = p["best"], p["pick"]
        bq = f"{cell(b['s'])} {pct(b['q'])} (n {b['n']:,})" if b else f"none with n of {MIN_N} or more"
        unread = [x for x in p["t"]["rows"] if x["share"] > 0 and x["n"] < MIN_N]
        if b and unread:
            bq += f"; not known for {', '.join(cell(x['s']) for x in unread)}, in use now"
        worst = "-"
        if k is not None:
            dec = f"route to {cell(k['s'])} ({pct(k['q'])}, n {k['n']:,})"
            if any(p is s for s in shaky):
                dec += f"; too close to call, changes at {100 * tol * (1 - FLIP):.2f} points"
            worst = f"{100 * max(0.0, shortfall_upper(k['ref'], k, r['z'])):.1f} points"
        elif p["thin"] and any(x["block"] for x in p["thin"]):
            dec = "quality data too thin to route on: measure the current supplier first"
        elif p["edge"] and (flips or not p["thin"]):
            dec = "leave: too close to call, see \"What would settle it\""
        elif p["thin"]:
            dec = "quality data too thin to route on"
        elif p["cands"]:
            dec = "leave: cheaper suppliers fall short on quality"
        else:
            dec = "no cheaper supplier" if id(p) in bad else "leave: already on the cheapest supplier"
        if id(p) in bad:
            dec += "; a supplier in use is clearly below the best, see \"Read first\""
        vol = f"{p['t']['vol']:,.0f}" if has_vol else "equal"
        now, after = ((pct(1 - p["cost"] / p["rev"]), pct(1 - p["new_cost"] / p["rev"])) if priced
                      else (unit_money(p["cost"], cur), unit_money(p["new_cost"], cur)))
        print(f"| {cell(p['t']['name'])} | {vol} | {now} | {bq} | {dec} | {after} | {worst} |")
    print()
    if r["m"] > 0:
        print("The worst-case shortfall is a one-sided 95% limit"
              + (f" shared across the {r['m']} quality comparisons made.\n" if r["m"] > 1 else ".\n"))

    if r["moved"]:
        print("## Check sample for each moved task\n")
        print("| Task | New supplier | Compare with | Units to check, each | Move back if the gap is above |"
              + (f" Months to collect at {pct(STAGE, 0)} of volume |" if has_vol else ""))
        print("|---|---|---|---|---|" + ("---|" if has_vol else ""))
        for p in r["moved"]:
            k = p["pick"]
            n = round_up(check_n(k["bar"], k, tol))
            print(f"| {cell(p['t']['name'])} | {cell(k['s'])} | {cell(k['bar']['s'])} | {n:,} | {points(tol)} |"
                  + (f" {max(0.1, n / (STAGE * p['t']['vol'])):.1f} |" if has_vol else ""))
        print("\nAt this size, a supplier that performs as measured is sent back by bad luck at most 5% of the time, and one "
              f"whose real gap is {points(2 * tol)} is caught 95% of the time. On fewer units, do not read the gap.\n")
        kept = sum(p["t"]["vol"] * (p["cost"] - (1 - STAGE) * p["pick"]["cost"] - STAGE * p["pick"]["bar"]["cost"])
                   for p in r["moved"])
        idle = [p for p in r["moved"] if p["pick"]["bar"]["share"] == 0]
        print(f"With {pct(STAGE, 0)} of each moved task kept on the supplier it is compared with, so quality stays measured, the "
              f"gain is {money(kept, cur)}{unit} instead of {money(r['gain'], cur)}."
              + (f" That supplier carries nothing today in {', '.join(cell(p['t']['name']) for p in idle)}, so its "
                 f"{pct(STAGE, 0)} is new volume." if idle else "") + "\n")

    edge = [(p, x) for p in r["plans"] for x in p["edge"]]
    if edge:
        print("## What would settle it\n")
        print(f"These suppliers read differently if the tolerance moves to {100 * tol * (1 - FLIP):.2f} or {100 * tol * (1 + FLIP):.2f} "
              "points. The sample is the one that gives the same answer at both, if the measured rates hold.\n")
        for p, x in edge:
            nn = n_needed(x["ref"], x, r["z"], tol, FLIP)
            print(f"- {cell(p['t']['name'])}, {cell(x['s'])}: {pct(x['q'])} on {plural(x['n'], 'unit')} against "
                  f"{pct(x['ref']['q'])} on {x['ref']['n']:,} for {cell(x['ref']['s'])}. "
                  + (f"Measure about {round_up(nn):,} units of each." if nn is not None else
                     "The measured gap is almost exactly the tolerance, so no practical sample would settle it if these rates "
                     "hold: choose a clearly wider or narrower tolerance for a reason customers would accept, or leave the "
                     "task where it is."))
        print()

    if r["thin"]:
        print("## Quality data too thin to route on\n")
        for p in r["thin"]:
            for x in p["thin"]:
                gain = p["t"]["vol"] * (p["new_cost"] - x["cost"])
                nm = f"- {cell(p['t']['name'])}, {cell(x['s'])}: "
                line = nm + f"{pct(x['q'])} on {plural(x['n'], 'unit')}."
                if x["block"]:
                    line = nm + (f"never measured, so start with at least {MIN_N} units." if x["n"] == 0 else line[len(nm):])
                    for y in x["block"]:
                        line += (f" {cell(y['s'])} carries {pct(y['share'], 0)} of this task now and "
                                 + ("was never measured" if y["n"] == 0 else f"was measured on only {plural(y['n'], 'unit')}")
                                 + f": measure it first, on at least {MIN_N} units.")
                        if x["n"] >= MIN_N:
                            # an unmeasured supplier is assumed to do as well as this one, only to size the sample
                            nn = n_needed(y if y["n"] else dict(x), x, r["z_all"], tol)
                            line += (" No practical sample would settle it if its rate so far holds." if nn is None else
                                     f" If it turns out to do as well as {cell(x['s'])}, showing that nothing is lost takes "
                                     f"about {round_up(nn):,} units of each." if y["n"] == 0 else
                                     f" If its {pct(y['q'])} so far holds, about {round_up(nn):,} units of each would settle it.")
                elif x["n"] == 0:
                    line = nm + f"never measured. Start with at least {MIN_N} units."
                elif x["bar"] is None:
                    line += f" No other supplier of this task has {MIN_N} measured units, so there is no bar to test against."
                elif any(x is e for e in p["edge"]):
                    line += " Close to the line: the sample is under \"What would settle it\"."
                else:
                    y = x["ref"] if x["n"] >= MIN_N else x["bar"]
                    nn = n_needed(y, x, r["z"], tol)
                    gap = y["q"] - x["q"]
                    if nn is None:
                        line += (f" The measured gap to {cell(y['s'])} is almost exactly the tolerance, so no practical "
                                 "sample would settle it if these rates hold.")
                    else:
                        line += (f" About {round_up(nn):,} units each for it and {cell(y['s'])} would settle it if these "
                                 "rates hold"
                                 + (f": so far it is {points(round(gap, 3))} below, which would rule it out, but this sample "
                                    "does not prove that." if gap > tol else "."))
                print(line + f" Worth up to {money(gain, cur)}{unit} if it clears.")
        print()
    warn = []
    for p in r["plans"]:
        for x in p["t"]["rows"]:
            nm = f"{cell(p['t']['name'])}, {cell(x['s'])}: "
            if x["n"] == 0 and x["q"] > 0:
                warn.append(nm + f"a quality of {pct(x['q'])} is given on 0 units, so it is treated as never measured.")
            elif x["n"] == 0 and x["share"] > 0:
                warn.append(nm + "in use now and never measured.")
            elif 0 < x["n"] < MIN_N:
                warn.append(nm + f"{pct(x['q'])} rests on {plural(x['n'], 'unit')}, fewer than the {MIN_N} needed, so it is not used.")
        prices = [x["price"] for x in p["t"]["rows"]]
        if p["pick"] is not None and max(prices) - min(prices) > 1e-9:
            warn.append(f"{cell(p['t']['name'])}: the price differs by supplier, so customers may be choosing the supplier. "
                        "Do not move them to another one while charging the old price.")
        if priced and p["new_cost"] > p["rev"] + 1e-9:
            warn.append(f"{cell(p['t']['name'])}: still sold below cost after routing. This is a pricing problem.")
    if warn:
        print("## Check these\n")
        for w in warn:
            print("- " + w)
        print()

    print("## Sensitivity to the tolerance\n")
    print(f"| Tolerance, points | Tasks moved | {'Blended margin' if priced else 'Cost'} | Gain{unit} | Reading |")
    print("|---|---|---|---|---|")
    for f in (0.25, 0.5, 0.9, 1.0, 1.1, 1.5, 2.0):
        v = route(tasks, tol * f)
        level = pct(1 - v["cost1"] / v["rev"]) if priced else money(v["cost1"], cur)
        print(f"| {100 * tol * f:.2f}{' (used)' if f == 1.0 else ''} | {len(v['moved'])} | {level} | {money(v['gain'], cur)} | "
              f"{v['verdict']} |")
    print()
    if r["moved"]:
        print("| Moved task | Saving disappears if the new supplier's cost rises by |")
        print("|---|---|")
        for p in r["moved"]:
            k = p["pick"]
            room = (p["cost"] - k["cost"]) / k["cost"] if k["cost"] > 0 else None
            print(f"| {cell(p['t']['name'])} | {'not a percentage: it costs nothing now' if room is None else pct(room)}"
                  f"{' (thin: a small price change undoes it)' if room is not None and room < FLIP else ''} |")
        print()
    print("## What this does not show\n")
    print("- Whether your quality measure is what customers care about. It only sees what you scored.")
    print("- Whether the cheaper supplier was tested on the same mix of work. If it only got easy units, its rate flatters it.")
    print("- Capacity, contract minimums, switching cost, or what happens if one supplier fails.")
    if not priced:
        print("- Margin. Set the saving against what the subscription earns per month to see it.")
    print("- What customers think of automatic selection. Tell them where the supplier matters to them.")
    print(f"\nOur rules of thumb, not standards: the {MIN_N}-unit minimum, the {pct(FLIP, 0)} change in an input behind \"too close "
          f"to call\", the third of the gain that is said beside the verdict, and the {pct(STAGE, 0)} rollout stage and share kept back.")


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
