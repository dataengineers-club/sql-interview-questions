"""Independent answers in plain Python, computed straight from the CSV files.

No SQL and no DuckDB here. Each function re-implements the rule stated in the
exercise (see chapters/*/NOTES.md) and returns the rows the solution should
return. test_independent.py compares them with tests/expected/*.csv, which were
produced by the SQL solutions. Two different implementations agreeing is the
evidence that the expected outputs are right.
"""
import csv
import datetime as dt
import importlib.util
import math
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from helpers import DATA

_spec = importlib.util.spec_from_file_location("generate", DATA / "generate.py")
_gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gen)
SCHEMA = _gen.SCHEMA


def _parse(value, typ):
    if value == "":
        return None
    if typ == "INTEGER":
        return int(value)
    if typ.startswith("DECIMAL"):
        return Decimal(value)
    if typ == "DATE":
        return dt.date.fromisoformat(value)
    if typ == "TIMESTAMP":
        return dt.datetime.fromisoformat(value)
    return value


_cache = {}


def table(name):
    if name not in _cache:
        cols = SCHEMA[name]
        with open(DATA / f"{name}.csv", newline="") as f:
            r = csv.reader(f)
            next(r)
            _cache[name] = [{c: _parse(v, t) for (c, t), v in zip(cols, row)} for row in r]
    return _cache[name]


def rnd(x, n):
    """Round half away from zero, like SQL ROUND."""
    if x is None:
        return None
    q = Decimal(1).scaleb(-n)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


def month(ts):
    return dt.date(ts.year, ts.month, 1)


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return dt.date(d.year + y, m + 1, 1)


def days(start, end):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def live_orders():
    return {o["order_id"]: o for o in table("orders") if o["status"] != "cancelled"}


def line_rev(it):
    return None if it["unit_price"] is None else it["quantity"] * it["unit_price"]


def ssum(values):
    """SQL SUM: NULLs ignored, NULL when nothing is left."""
    vals = [v for v in values if v is not None]
    return sum(vals) if vals else None


def product_revenue():
    """(category_id, product_name) -> revenue, units for products that sold (non-cancelled)."""
    live = live_orders()
    prods = {p["product_id"]: p for p in table("products")}
    rev, units = defaultdict(list), defaultdict(int)
    for it in table("order_items"):
        if it["order_id"] in live and it["product_id"] in prods:
            rev[it["product_id"]].append(line_rev(it))
            units[it["product_id"]] += it["quantity"]
    return {pid: (prods[pid]["category_id"], prods[pid]["product_name"], ssum(v), units[pid])
            for pid, v in rev.items()}


def cat_names():
    return {c["category_id"]: c["category_name"] for c in table("categories")}


def competition_rank(values):
    """values sorted already in rank order; returns RANK() style ranks."""
    ranks, prev = [], object()
    for i, v in enumerate(values, 1):
        ranks.append(i if v != prev else ranks[-1])
        prev = v
    return ranks


# --------------------------------------------------------------------------- chapter 3
def q01():
    prods = table("products")
    has_products = {p["category_id"] for p in prods}
    totals = defaultdict(Decimal)
    for pid, (cat, _, rev, _) in product_revenue().items():
        totals[cat] += rev or 0
    names = cat_names()
    return [(names[c], totals.get(c, Decimal(0))) for c in has_products]


def q02():
    bought = {o["customer_id"] for o in live_orders().values()}
    return sorted({(c["customer_id"], c["customer_name"]) for c in table("customers")
                   if c["customer_id"] not in bought})


def q03():
    ids = {p["product_id"] for p in table("products")}
    out = []
    for it in table("order_items"):
        if it["product_id"] is None:
            out.append(("missing product_id", it["order_id"], it["line_no"], None))
        elif it["product_id"] not in ids:
            out.append(("unknown product_id", it["order_id"], it["line_no"], it["product_id"]))
    return out


def q04():
    rev, paid = defaultdict(Decimal), defaultdict(Decimal)
    for it in table("order_items"):
        rev[it["order_id"]] += line_rev(it) or 0
    for p in table("payments"):
        paid[p["order_id"]] += p["amount"]
    out = defaultdict(lambda: [Decimal(0), Decimal(0)])
    for oid, o in live_orders().items():
        m = month(o["order_ts"])
        out[m][0] += rev.get(oid, 0)
        out[m][1] += paid.get(oid, 0)
    return [(m, a, b) for m, (a, b) in out.items()]


def q05():
    known = ["pending", "shipped", "delivered", "cancelled"]
    counts = defaultdict(Counter)
    for o in table("orders"):
        s = (o["status"] or "").strip().lower()
        counts[month(o["order_ts"])][s if s in known else "other"] += 1
    return [(m, *[c[k] for k in known + ["other"]], sum(c.values())) for m, c in counts.items()]


def q06():
    per = defaultdict(Counter)
    for o in live_orders().values():
        per[month(o["order_ts"])][o["customer_id"]] += 1
    out = []
    for m, c in per.items():
        active = len(c)
        rep = sum(1 for v in c.values() if v >= 2)
        out.append((m, active, rep, rnd(rep / active, 3)))
    return out


def q07():
    live = live_orders()
    per_order = defaultdict(set)
    for it in table("order_items"):
        if it["order_id"] in live and it["product_id"] is not None:
            per_order[it["order_id"]].add(it["product_id"])
    pairs = Counter()
    for prods in per_order.values():
        s = sorted(prods)
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                pairs[(s[i], s[j])] += 1
    names = {p["product_id"]: p["product_name"] for p in table("products")}
    rows = [(names[a], names[b], n) for (a, b), n in pairs.items() if n >= 8 and a in names and b in names]
    return sorted(rows, key=lambda r: (-r[2], r[0], r[1]))


# --------------------------------------------------------------------------- chapter 4
def order_amounts():
    live = live_orders()
    lines = defaultdict(list)
    for it in table("order_items"):
        if it["order_id"] in live:
            lines[it["order_id"]].append(line_rev(it))
    return {oid: (live[oid]["customer_id"], ssum(v)) for oid, v in lines.items()}


def q08():
    amounts = order_amounts()
    per = defaultdict(list)
    for oid, (cid, a) in amounts.items():
        if a is not None:
            per[cid].append(a)
    avg = {c: sum(v) / len(v) for c, v in per.items()}
    return [(oid, cid, a, rnd(avg[cid], 2)) for oid, (cid, a) in amounts.items()
            if a is not None and cid in avg and a > avg[cid]]


def q09():
    used = {it["product_id"] for it in table("order_items")}
    return [(p["product_id"], p["product_name"]) for p in table("products") if p["product_id"] not in used]


def first_order_month():
    first = {}
    for o in live_orders().values():
        c = o["customer_id"]
        if c not in first or o["order_ts"] < first[c]:
            first[c] = o["order_ts"]
    return {c: month(t) for c, t in first.items()}


def q10():
    return list(Counter(first_order_month().values()).items())


def daily_revenue_map(only_live=True):
    live = live_orders()
    per = defaultdict(list)
    for it in table("order_items"):
        if it["order_id"] in live:
            per[live[it["order_id"]]["order_ts"].date()].append(line_rev(it))
    return {d: ssum(v) for d, v in per.items()}


def q11():
    daily = daily_revenue_map()
    out = []
    for d, r in daily.items():
        if dt.date(2025, 3, 1) <= d <= dt.date(2025, 3, 31):
            lw = daily.get(d - dt.timedelta(days=7))
            out.append((d, r, lw, None if r is None or lw is None else r - lw))
    return out


def q12():
    cats = {c["category_id"]: c for c in table("categories")}

    def top(cid):
        seen = set()
        while True:
            c = cats.get(cid)
            if c is None or cid in seen:
                return None          # orphan or loop: not reachable from a root
            if c["parent_id"] is None:
                return c["category_name"]
            seen.add(cid)
            cid = c["parent_id"]

    totals = defaultdict(list)
    for pid, (cat, _, rev, _) in product_revenue().items():
        totals[top(cat) or "Unassigned"].append(rev)
    return [(k, ssum(v)) for k, v in totals.items()]


# --------------------------------------------------------------------------- chapter 5
def q13():
    names = cat_names()
    by_cat = defaultdict(list)
    for pid, (cat, pname, _, units) in product_revenue().items():
        by_cat[cat].append((pname, units))
    out = []
    for cat, items in by_cat.items():
        items.sort(key=lambda x: (-x[1], x[0]))
        units = [u for _, u in items]
        ranks = competition_rank(units)
        dense = [len(set(units[:i + 1])) for i in range(len(units))]
        for i, (pname, u) in enumerate(items):
            out.append((names[cat], pname, u, i + 1, ranks[i], dense[i]))
    return sorted(out, key=lambda r: (r[0], r[3]))


def q14():
    daily = daily_revenue_map()
    run, out = Decimal(0), []
    for d in sorted(daily):
        if dt.date(2025, 3, 1) <= d <= dt.date(2025, 3, 31):
            r = daily[d] or Decimal(0)
            run += r
            out.append((d, r, run))
    return out


def ranked_revenue():
    names = cat_names()
    by_cat = defaultdict(list)
    for pid, (cat, pname, rev, _) in product_revenue().items():
        by_cat[cat].append((pname, rev))
    return names, by_cat


def q15():
    names, by_cat = ranked_revenue()
    out = []
    for cat, items in by_cat.items():
        items.sort(key=lambda x: (-x[1], x[0]))
        ranks = competition_rank([r for _, r in items])
        out += [(names[cat], p, r, k) for (p, r), k in zip(items, ranks) if k <= 3]
    return sorted(out, key=lambda r: (r[0], r[3], r[1]))


def q16():
    daily = daily_revenue_map()
    spine = list(days(dt.date(2025, 1, 26), dt.date(2025, 2, 28)))
    vals = [daily.get(d) or Decimal(0) for d in spine]
    out = []
    for i, d in enumerate(spine):
        if d >= dt.date(2025, 2, 1):
            window = vals[max(0, i - 6):i + 1]
            out.append((d, vals[i], rnd(sum(window) / len(window), 2) if len(window) == 7 else None))
    return out


def q17():
    live = live_orders()
    per = defaultdict(list)
    for it in table("order_items"):
        if it["order_id"] in live:
            per[month(live[it["order_id"]]["order_ts"])].append(line_rev(it))
    first, last = min(per), max(per)
    out, prev, m = [], None, first
    while m <= last:
        r = ssum(per.get(m, [])) or Decimal(0)
        growth = None if prev in (None, 0) else rnd(100.0 * float(r - prev) / float(prev), 1)
        out.append((m, r, prev, growth))
        prev, m = r, add_months(m, 1)
    return out


def q18():
    names, by_cat = ranked_revenue()
    out = []
    for cat, items in by_cat.items():
        total = ssum(r for _, r in items)
        for p, r in sorted(items, key=lambda x: (-x[1], x[0])):
            pct = None if not total else rnd(100.0 * float(r) / float(total), 1)
            out.append((names[cat], p, r, pct))
    return sorted(out, key=lambda x: (x[0], -x[2], x[1]))


def q19():
    per = defaultdict(list)
    for e in table("app_events"):
        per[e["user_id"]].append((e["event_time"], e["event_id"], e["event_type"]))
    out = []
    for u, evs in per.items():
        evs.sort()
        out.append((u, evs[0][2], evs[0][0], evs[-1][2], evs[-1][0]))
    return out


def percentile_cont(values, p):
    s = sorted(values)
    pos = p * (len(s) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def q20():
    per = defaultdict(list)
    for t in table("trips"):
        if t["status"] == "completed" and t["pickup_at"] and t["dropoff_at"]:
            per[t["city"]].append((t["dropoff_at"] - t["pickup_at"]).total_seconds() / 60.0)
    return [(c, len(v), rnd(percentile_cont(v, 0.5), 1), rnd(percentile_cont(v, 0.9), 1))
            for c, v in per.items()]


# --------------------------------------------------------------------------- chapter 6
def q21():
    c = Counter((r["customer_id"], r["email"], r["city"], r["updated_at"]) for r in table("customers_raw"))
    return [(*k, n) for k, n in c.items() if n > 1]


def latest_raw():
    best = {}
    for r in table("customers_raw"):
        if r["customer_id"] is None:
            continue
        key = (r["updated_at"] is not None, r["updated_at"] or dt.datetime.min, r["ingest_id"])
        if r["customer_id"] not in best or key > best[r["customer_id"]][0]:
            best[r["customer_id"]] = (key, r)
    return {c: r for c, (_, r) in best.items()}


def q22():
    return [(c, r["email"], r["city"], r["updated_at"]) for c, r in latest_raw().items()]


def q23():
    per = defaultdict(list)
    for e in table("app_events"):
        per[(e["user_id"], e["event_type"])].append(e)
    out = []
    for evs in per.values():
        evs.sort(key=lambda e: (e["event_time"], e["event_id"]))
        for i, e in enumerate(evs):
            if i and (e["event_time"] - evs[i - 1]["event_time"]).total_seconds() <= 5:
                continue
            out.append((e["event_id"], e["user_id"], e["event_type"], e["event_time"]))
    return out


q24 = q22


def q25():
    seen, out = set(), []
    for r in table("customer_import"):
        k = (r["customer_id"], r["email"], r["city"], r["updated_at"])
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


# --------------------------------------------------------------------------- chapter 7
def q26():
    ts = [o["order_ts"] for o in table("orders")
          if dt.datetime(2025, 12, 22) <= o["order_ts"] < dt.datetime(2026, 1, 5)]
    out = []
    for grain, f in [("day", lambda t: t.date()),
                     ("week (Monday)", lambda t: t.date() - dt.timedelta(days=t.weekday())),
                     ("week (Sunday)", lambda t: t.date() - dt.timedelta(days=(t.weekday() + 1) % 7)),
                     ("month", month)]:
        out += [(grain, k, n) for k, n in Counter(f(t) for t in ts).items()]
    return out


def q27():
    c = Counter(o["order_ts"].date() for o in live_orders().values())
    return [(d, c.get(d, 0)) for d in days(dt.date(2025, 2, 1), dt.date(2025, 2, 28))]


def q28():
    ny, utc = ZoneInfo("America/New_York"), dt.timezone.utc
    u, loc = Counter(), Counter()
    for e in table("app_events"):
        t = e["event_time"]
        u[t.date()] += 1
        loc[t.replace(tzinfo=utc).astimezone(ny).date()] += 1
    return [(d, u.get(d, 0), loc.get(d, 0)) for d in set(u) | set(loc)]


def q29():
    out = []
    for d in days(dt.date(2025, 3, 1), dt.date(2025, 3, 31)):
        active = {s["customer_id"] for s in table("subscriptions")
                  if s["start_date"] <= d and (s["end_date"] is None or s["end_date"] > d)}
        out.append((d, len(active)))
    return out


# --------------------------------------------------------------------------- chapter 8
def streaks():
    per = defaultdict(set)
    for r in table("logins"):
        per[r["user_id"]].add(r["login_ts"].date())
    out = []
    for u, ds in per.items():
        ds = sorted(ds)
        start = prev = ds[0]
        for d in ds[1:]:
            if d != prev + dt.timedelta(days=1):
                out.append((u, start, prev, (prev - start).days + 1))
                start = d
            prev = d
        out.append((u, start, prev, (prev - start).days + 1))
    return out


q30 = streaks


def q31():
    best = {}
    for u, start, _, n in streaks():
        if u not in best or (n, -start.toordinal()) > (best[u][0], -best[u][1].toordinal()):
            best[u] = (n, start)
    return [(u["user_id"], *best.get(u["user_id"], (0, None))) for u in table("users")]


def sessions():
    """{(user, session_no): [events]} with the more-than-30-minutes rule."""
    per = defaultdict(list)
    for e in table("app_events"):
        per[e["user_id"]].append(e)
    out = {}
    for u, evs in per.items():
        evs.sort(key=lambda e: (e["event_time"], e["event_id"]))
        n = 0
        for i, e in enumerate(evs):
            if i == 0 or e["event_time"] - evs[i - 1]["event_time"] > dt.timedelta(minutes=30):
                n += 1
            out.setdefault((u, n), []).append(e)
    return out


def q32():
    return [(u, e["event_id"], e["event_time"], n) for (u, n), evs in sessions().items() for e in evs]


def q33():
    per = defaultdict(list)
    for evs in sessions().values():
        start, end = evs[0]["event_time"], evs[-1]["event_time"]
        per[start.date()].append(((end - start).total_seconds() / 60.0, len(evs)))
    out = []
    for d, ss in per.items():
        n = len(ss)
        out.append((d, n, rnd(sum(m for m, _ in ss) / n, 1), rnd(sum(k for _, k in ss) / n, 1),
                    rnd(100.0 * sum(1 for _, k in ss if k == 1) / n, 1)))
    return out


def q34():
    per = defaultdict(list)
    for s in table("shifts"):
        per[s["driver_id"]].append((s["shift_start"], s["shift_end"]))
    out = []
    for d, ss in per.items():
        ss.sort()
        cur_s, cur_e, n = ss[0][0], ss[0][1], 1
        for s, e in ss[1:]:
            if s > cur_e:
                out.append((d, cur_s, cur_e, n))
                cur_s, cur_e, n = s, e, 1
            else:
                cur_e, n = max(cur_e, e), n + 1
        out.append((d, cur_s, cur_e, n))
    return out


# --------------------------------------------------------------------------- chapter 9
def q35():
    wm = next(w["last_loaded_at"] for w in table("etl_watermark") if w["table_name"] == "customer_changes")
    read_from = wm - dt.timedelta(days=1)
    best = {}
    for c in table("customer_changes"):
        if c["changed_at"] > read_from:
            if c["customer_id"] not in best or c["seq"] > best[c["customer_id"]]["seq"]:
                best[c["customer_id"]] = c
    return [(c["seq"], c["customer_id"], c["op"], c["email"], c["city"], c["changed_at"]) for c in best.values()]


def q36():
    dim = {r["customer_id"]: dict(r) for r in table("dim_customer")}
    for cid, r in latest_raw().items():
        if cid in dim:
            if (dim[cid]["email"], dim[cid]["city"]) != (r["email"], r["city"]):
                dim[cid].update(email=r["email"], city=r["city"], updated_at=r["updated_at"])
        else:
            dim[cid] = dict(customer_id=cid, email=r["email"], city=r["city"], updated_at=r["updated_at"])
    return [(r["customer_id"], r["email"], r["city"], r["updated_at"]) for r in dim.values()]


def q37():
    best = {}
    for c in table("customer_changes"):
        if c["customer_id"] not in best or c["seq"] > best[c["customer_id"]]["seq"]:
            best[c["customer_id"]] = c
    return [(c["customer_id"], c["email"], c["city"], c["seq"]) for c in best.values() if c["op"] != "D"]


def q38():
    per = defaultdict(list)
    for s in table("customer_snapshots"):
        per[s["customer_id"]].append(s)
    out = []
    for cid, snaps in per.items():
        snaps.sort(key=lambda s: s["snapshot_date"])
        versions = []
        for i, s in enumerate(snaps):
            if i == 0 or (s["email"], s["city"]) != (snaps[i - 1]["email"], snaps[i - 1]["city"]):
                versions.append(s)
        for i, v in enumerate(versions):
            nxt = versions[i + 1]["snapshot_date"] if i + 1 < len(versions) else None
            out.append((cid, v["email"], v["city"], v["snapshot_date"], nxt, nxt is None))
    return out


def q39():
    day = dt.date(2025, 6, 15)
    rows = {r["order_date"]: (r["orders"], r["revenue"]) for r in table("daily_revenue") if r["order_date"] != day}
    ids, revs = set(), []
    live = live_orders()
    for it in table("order_items"):
        o = live.get(it["order_id"])
        if o and o["order_ts"].date() == day:
            ids.add(o["order_id"])
            revs.append(line_rev(it))
    if ids:
        rows[day] = (len(ids), ssum(revs) or Decimal(0))
    return [(d, n, r) for d, (n, r) in rows.items()]


# --------------------------------------------------------------------------- chapter 10
def q40():
    out = []
    cust = table("customers")
    out += [("customers.email not null", str(c["customer_id"]), None) for c in cust if c["email"] is None]
    counts = Counter(c["email"] for c in cust if c["email"] is not None)
    out += [("customers.email unique", str(c["customer_id"]), c["email"]) for c in cust
            if c["email"] is not None and counts[c["email"]] > 1]
    ok = {"pending", "shipped", "delivered", "cancelled"}
    out += [("orders.status accepted values", str(o["order_id"]), o["status"]) for o in table("orders")
            if o["status"] not in ok]
    return out


def _order_tuples(name):
    return [(o["order_id"], o["customer_id"], o["order_ts"], o["status"]) for o in table(name)]


def q41():
    src, tgt = set(_order_tuples("orders")), set(_order_tuples("orders_dw"))
    return ([("missing in target", *r) for r in src - tgt] + [("unexpected in target", *r) for r in tgt - src])


def q41_counts():
    s = Counter(r[2].date() for r in _order_tuples("orders"))
    t = Counter(r[2].date() for r in _order_tuples("orders_dw"))
    return [(d, s.get(d, 0), t.get(d, 0)) for d in set(s) | set(t) if s.get(d, 0) != t.get(d, 0)]


def q41_multiset():
    s, t = Counter(_order_tuples("orders")), Counter(_order_tuples("orders_dw"))
    return [(*r, s.get(r, 0), t.get(r, 0)) for r in set(s) | set(t) if s.get(r, 0) != t.get(r, 0)]


def q42():
    c = Counter(e["event_time"].date() for e in table("app_events"))
    ds = sorted(c)
    out = []
    for i, d in enumerate(ds):
        hist = [c[x] for x in ds[max(0, i - 7):i]]
        avg = sum(hist) / len(hist) if hist else None
        if len(hist) < 7:
            check = "not enough history"
        elif c[d] < 0.5 * avg:
            check = "too low"
        elif c[d] > 1.5 * avg:
            check = "too high"
        else:
            check = "ok"
        out.append((d, c[d], rnd(avg, 1) if avg is not None else None, check))
    return out


def q42_freshness():
    newest = max((e["event_time"] for e in table("app_events")), default=None)
    checked = dt.datetime(2025, 4, 1, 6, 0, 0)
    if newest is None:
        state = "stale (no rows)"
    else:
        state = "stale" if newest < checked - dt.timedelta(hours=6) else "fresh"
    return [(newest, checked, state)]


# --------------------------------------------------------------------------- chapter 11
def q43():
    per = defaultdict(list)
    for e in table("app_events"):
        per[e["user_id"]].append(e)
    steps = ["signup", "view_product", "add_to_cart", "purchase"]
    reached = Counter()
    for evs in per.values():
        t = None
        for k, step in enumerate(steps):
            times = [e["event_time"] for e in evs if e["event_type"] == step and (t is None or e["event_time"] >= t)]
            if not times:
                break
            t = min(times)
            reached[k] += 1
    out = []
    for k, step in enumerate(steps):
        prev = reached[k - 1] if k else None
        out.append((k + 1, step, reached[k], rnd(100.0 * reached[k] / prev, 1) if prev else None,
                    rnd(100.0 * reached[k] / reached[0], 1) if reached[0] else None))
    return out


def q44():
    months = defaultdict(set)
    for o in live_orders().values():
        months[o["customer_id"]].add(month(o["order_ts"]))
    max_month = max(m for ms in months.values() for m in ms)
    cohorts = defaultdict(list)
    for c, ms in months.items():
        cohorts[min(ms)].append(ms)
    out = []
    for cm, members in cohorts.items():
        size = len(members)
        row = [cm, size]
        for k in (1, 2, 3):
            target = add_months(cm, k)
            n = sum(1 for ms in members if target in ms)
            row.append(rnd(100.0 * n / size, 1) if target <= max_month else None)
        out.append(tuple(row))
    return out


def q45():
    mrr = defaultdict(Decimal)
    for i in table("invoices"):
        mrr[(i["customer_id"], i["invoice_month"])] += i["amount"]
    all_months = sorted({i["invoice_month"] for i in table("invoices")})
    first = {}
    for (c, m) in mrr:
        first[c] = min(first.get(c, m), m)
    totals = {m: defaultdict(Decimal) for m in all_months}
    for c, f in first.items():
        prev, paid_before = Decimal(0), 0
        for m in [x for x in all_months if x >= f]:
            cur = mrr.get((c, m), Decimal(0))
            delta = cur - prev
            if prev == 0 and cur > 0:
                kind = "new" if paid_before == 0 else "reactivation"
            elif prev > 0 and cur == 0:
                kind = "churn"
            elif cur > prev:
                kind = "expansion"
            elif cur < prev:
                kind = "contraction"
            else:
                kind = "unchanged"
            totals[m][kind] += delta
            totals[m]["ending"] += cur
            paid_before += cur > 0
            prev = cur
    return [(m, t["new"], t["expansion"], t["contraction"], t["churn"], t["reactivation"], t["ending"])
            for m, t in totals.items()]


ANSWERS = {f"q{n:02d}": globals()[f"q{n:02d}"] for n in range(1, 46)}
ANSWERS["q41_counts"] = q41_counts
ANSWERS["q41_multiset"] = q41_multiset
ANSWERS["q42_freshness"] = q42_freshness
