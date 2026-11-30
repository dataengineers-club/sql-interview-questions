#!/usr/bin/env python3
"""Generate the five practice datasets (shop, app, cdc, subs, rides) as CSV files.

Everything is synthetic and seeded, so every run produces byte-identical files.
Random "background" rows make the data look realistic; small scripted scenarios
add the edge cases the exercises talk about (ties, NULLs, gaps, duplicates,
late rows, overlapping intervals, a daylight saving change, and so on).

Usage:  python3 data/generate.py            (writes data/*.csv, data/schema.sql, data/load.sql)
        python3 data/generate.py --out DIR  (writes the same files somewhere else, used by the tests)
"""
import csv
import datetime as dt
import pathlib
import random
import sys
from decimal import Decimal, ROUND_HALF_UP

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE
rng = random.Random(42)

D = dt.date
T = dt.datetime


def money(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


FIRST = ["Ana", "Ben", "Cara", "Dan", "Eva", "Finn", "Gia", "Hugo", "Ines", "Jon", "Kai", "Lena",
         "Max", "Nora", "Omar", "Pia", "Quinn", "Rosa", "Sam", "Tara", "Uma", "Vic", "Wes", "Yara",
         "Zoe", "Leo", "Mia", "Noah", "Ivy", "Eli", "Ada", "Theo", "Lia", "Raj", "Sofia", "Tom"]
LAST = ["Adams", "Brooks", "Chen", "Diaz", "Evans", "Fischer", "Garcia", "Hill", "Ito", "Jensen",
        "Khan", "Lopez", "Moreau", "Novak", "Okafor", "Park", "Rossi", "Silva", "Tanaka", "Weber"]
CITIES = ["Austin", "Boston", "Chicago", "Denver", "Lisbon", "Madrid", "Porto", "Seattle", "Toronto", "Leeds"]

# --------------------------------------------------------------------------------------------
# Schema: table -> list of (column, type). Order here is the CSV column order.
# --------------------------------------------------------------------------------------------
SCHEMA = {
    # shop
    "categories": [("category_id", "INTEGER"), ("category_name", "VARCHAR"), ("parent_id", "INTEGER")],
    "products": [("product_id", "INTEGER"), ("product_name", "VARCHAR"), ("category_id", "INTEGER"),
                 ("list_price", "DECIMAL(10,2)")],
    "customers": [("customer_id", "INTEGER"), ("customer_name", "VARCHAR"), ("email", "VARCHAR"),
                  ("city", "VARCHAR"), ("signup_date", "DATE")],
    "orders": [("order_id", "INTEGER"), ("customer_id", "INTEGER"), ("order_ts", "TIMESTAMP"),
               ("status", "VARCHAR")],
    "order_items": [("order_id", "INTEGER"), ("line_no", "INTEGER"), ("product_id", "INTEGER"),
                    ("quantity", "INTEGER"), ("unit_price", "DECIMAL(10,2)")],
    "payments": [("payment_id", "INTEGER"), ("order_id", "INTEGER"), ("amount", "DECIMAL(10,2)"),
                 ("method", "VARCHAR"), ("paid_ts", "TIMESTAMP")],
    "orders_dw": [("order_id", "INTEGER"), ("customer_id", "INTEGER"), ("order_ts", "TIMESTAMP"),
                  ("status", "VARCHAR")],
    "daily_revenue": [("order_date", "DATE"), ("orders", "INTEGER"), ("revenue", "DECIMAL(12,2)")],
    # app
    "users": [("user_id", "INTEGER"), ("user_name", "VARCHAR"), ("country", "VARCHAR"),
              ("signup_date", "DATE")],
    "app_events": [("event_id", "INTEGER"), ("user_id", "INTEGER"), ("event_type", "VARCHAR"),
                   ("event_time", "TIMESTAMP")],
    "logins": [("login_id", "INTEGER"), ("user_id", "INTEGER"), ("login_ts", "TIMESTAMP")],
    # cdc
    "customers_raw": [("customer_id", "INTEGER"), ("email", "VARCHAR"), ("city", "VARCHAR"),
                      ("updated_at", "TIMESTAMP"), ("ingest_id", "INTEGER")],
    "customer_changes": [("seq", "INTEGER"), ("customer_id", "INTEGER"), ("op", "VARCHAR"),
                         ("email", "VARCHAR"), ("city", "VARCHAR"), ("changed_at", "TIMESTAMP")],
    "customer_import": [("customer_id", "INTEGER"), ("email", "VARCHAR"), ("city", "VARCHAR"),
                        ("updated_at", "TIMESTAMP")],
    "etl_watermark": [("table_name", "VARCHAR"), ("last_loaded_at", "TIMESTAMP")],
    "customer_snapshots": [("snapshot_date", "DATE"), ("customer_id", "INTEGER"), ("email", "VARCHAR"),
                           ("city", "VARCHAR")],
    "dim_customer": [("customer_id", "INTEGER"), ("email", "VARCHAR"), ("city", "VARCHAR"),
                     ("updated_at", "TIMESTAMP")],
    # subs
    "plans": [("plan_id", "INTEGER"), ("plan_name", "VARCHAR"), ("monthly_price", "DECIMAL(10,2)")],
    "subscriptions": [("subscription_id", "INTEGER"), ("customer_id", "INTEGER"), ("plan_id", "INTEGER"),
                      ("start_date", "DATE"), ("end_date", "DATE")],
    "invoices": [("invoice_id", "INTEGER"), ("subscription_id", "INTEGER"), ("customer_id", "INTEGER"),
                 ("invoice_month", "DATE"), ("amount", "DECIMAL(10,2)")],
    # rides
    "drivers": [("driver_id", "INTEGER"), ("driver_name", "VARCHAR"), ("city", "VARCHAR")],
    "trips": [("trip_id", "INTEGER"), ("driver_id", "INTEGER"), ("city", "VARCHAR"), ("status", "VARCHAR"),
              ("requested_at", "TIMESTAMP"), ("pickup_at", "TIMESTAMP"), ("dropoff_at", "TIMESTAMP"),
              ("fare", "DECIMAL(10,2)")],
    "shifts": [("shift_id", "INTEGER"), ("driver_id", "INTEGER"), ("shift_start", "TIMESTAMP"),
               ("shift_end", "TIMESTAMP")],
}

DATASET = {
    "shop": ["categories", "products", "customers", "orders", "order_items", "payments", "orders_dw",
             "daily_revenue"],
    "app": ["users", "app_events", "logins"],
    "cdc": ["customers_raw", "customer_import", "customer_changes", "etl_watermark", "customer_snapshots", "dim_customer"],
    "subs": ["plans", "subscriptions", "invoices"],
    "rides": ["drivers", "trips", "shifts"],
}

TABLES = {}


def rand_ts(day, h0=0, h1=24):
    """Random timestamp (whole seconds) on a given day between hour h0 and h1."""
    secs = rng.randrange(h0 * 3600, h1 * 3600)
    return T(day.year, day.month, day.day) + dt.timedelta(seconds=secs)


def person(i):
    return FIRST[i % len(FIRST)], LAST[(i * 7) % len(LAST)]


# ============================================================================================
# shop
# ============================================================================================
def gen_shop():
    categories = [
        (1, "Electronics", None), (2, "Phones", 1), (3, "Laptops", 1), (4, "Audio", 1),
        (5, "Headphones", 4), (6, "Home", None), (7, "Kitchen", 6), (8, "Furniture", 6),
        (9, "Games", None), (10, "Board Games", 9), (11, "Video Games", 9), (12, "Gift Cards", None),
        (13, "Vinyl", 4),          # has products, never sold
        (14, "Clearance", 99),     # orphan: parent 99 does not exist
    ]
    products = []
    pid = 1
    catalog = {
        2: [("Phone Mini", 399), ("Phone Plus", 699), ("Phone Case", 19), ("Screen Guard", 12)],
        3: [("Laptop 13", 999), ("Laptop 15", 1299), ("Laptop Sleeve", 29)],
        4: [("Bluetooth Speaker", 79), ("Soundbar", 199)],
        5: [("Earbuds", 59), ("Studio Headphones", 149), ("Kids Headphones", 25)],
        7: [("Chef Knife", 45), ("Coffee Grinder", 89), ("Kettle", 39), ("Mug Set", 24)],
        8: [("Desk Chair", 189), ("Standing Desk", 449), ("Bookshelf", 129)],
        10: [("Castle Builders", 25), ("Space Traders", 25), ("Word Duel", 25), ("Dragon Quest Cards", 25),
             ("River Race", 25)],
        11: [("Kart Racer", 59), ("Puzzle Island", 39), ("Galaxy Siege", 69)],
        12: [("Gift Card 50", 50)],
        13: [("Jazz Classics LP", 32), ("Synth Pop LP", 28)],
        14: [("Old Model Charger", 9), ("Faded Poster", 5)],
    }
    for cat in sorted(catalog):
        for name, price in catalog[cat]:
            products.append((pid, name, cat, money(price)))
            pid += 1
    # one product with an unknown list price
    products.append((pid, "Mystery Box", 7, None))
    mystery_id = pid
    prod_by_cat = {}
    for p in products:
        prod_by_cat.setdefault(p[2], []).append(p)
    board_games = [p[0] for p in prod_by_cat[10]]
    never_sold = {p[0] for p in prod_by_cat[13]} | {mystery_id, prod_by_cat[8][2][0]}  # Vinyl, Mystery Box, Bookshelf
    sellable = [p for p in products if p[2] not in (10,) and p[0] not in never_sold]
    price = {p[0]: p[3] for p in products}

    # customers
    customers = []
    for cid in range(1, 121):
        f, l = person(cid)
        email = f"{f.lower()}.{l.lower()}{cid}@shop.test"
        signup = D(2025, 1, 1) + dt.timedelta(days=int(rng.triangular(0, 380, 30)))
        customers.append([cid, f"{f} {l}", email, rng.choice(CITIES), signup])
    # data quality scenarios (Q40): a missing email and an email shared by two customers
    customers[44][2] = None
    customers[63][2] = customers[62][2]

    # orders: background
    orders = []  # (customer_id, ts, status)
    start, end = D(2025, 1, 1), D(2026, 1, 31)
    for c in customers:
        cid, signup = c[0], c[4]
        if cid >= 111:          # 111..120 never order
            continue
        if cid in (105, 106):   # only cancelled orders
            orders.append((cid, rand_ts(max(signup, start), 8, 22), "cancelled"))
            if cid == 105:
                orders.append((cid, rand_ts(max(signup, start) + dt.timedelta(days=20), 8, 22), "cancelled"))
            continue
        day = max(signup, start)
        if day > end:
            day = end - dt.timedelta(days=rng.randrange(0, 20))
        n = 1 if cid == 100 else 1 + int(rng.expovariate(1 / 8))
        for _ in range(n):
            if day > end:
                break
            r = rng.random()
            status = ("delivered" if r < 0.72 else "shipped" if r < 0.83 else "pending" if r < 0.89
                      else "cancelled")
            orders.append((cid, rand_ts(day, 7, 24), status))
            day = day + dt.timedelta(days=1 + int(rng.expovariate(1 / 24)))
    # scripted orders (customer ids chosen among regular customers)
    scripted = [
        (7, T(2025, 12, 31, 23, 59, 59), "delivered"),   # last second of the year
        (8, T(2026, 1, 1, 0, 0, 0), "delivered"),        # exactly midnight
        (9, T(2026, 1, 5, 0, 0, 0), "shipped"),          # midnight, start of the next week
        (10, T(2025, 6, 15, 9, 30, 0), "delivered"),     # day rebuilt in Q39
        (11, T(2025, 6, 15, 18, 45, 0), "delivered"),
    ]
    orders += scripted
    # unknown and dirty status values (Q05, Q40)
    dirty = ["Delivered", "Delivered", "Delivered", "shipped ", "shipped ", "on_hold", "on_hold"]
    orders.sort(key=lambda o: (o[1], o[0]))
    idx = sorted(rng.sample(range(50, len(orders) - 50), len(dirty)))
    for i, s in zip(idx, dirty):
        orders[i] = (orders[i][0], orders[i][1], s)
    orders = [(i + 1001, *o) for i, o in enumerate(orders)]
    # remove one whole week of February 2025 so there are visible gaps (Q16, Q27)
    orders = [o for o in orders if not (T(2025, 2, 10) <= o[2] < T(2025, 2, 13))]

    # order items
    items = []
    bundles = [(1, 3), (5, 7), (14, 16)]   # product pairs that are often bought together
    for oid, cid, ts, status in orders:
        lines = []
        if rng.random() < 0.16:
            a, b = rng.choice(bundles)
            lines += [a, b]
        for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
            lines.append(rng.choice(sellable)[0])
        if rng.random() < 0.02:
            lines.append(lines[0])   # same product twice in one order
        for ln, prod in enumerate(lines, start=1):
            qty = rng.choice([1, 1, 1, 1, 2, 2, 3])
            up = price[prod]
            if rng.random() < 0.1:
                up = money(up * Decimal("0.9"))
            items.append([oid, ln, prod, qty, up])
    # Board Games sales are scripted so that units sold tie: 10, 10, 7, 7, 5 (Q13, Q15)
    bg_units = dict(zip(board_games, [10, 10, 7, 7, 5]))
    live = [o for o in orders if o[3] in ("delivered", "shipped")]
    for prod, units in bg_units.items():
        left = units
        while left > 0:
            q = min(left, rng.choice([1, 2, 3]))
            o = rng.choice(live)
            ln = 1 + max(it[1] for it in items if it[0] == o[0])
            items.append([o[0], ln, prod, q, money(25)])
            left -= q
    # orphan lines (Q03): NULL product_id and ids of products deleted from the catalog
    order_ids = [o[0] for o in orders if o[3] != "cancelled"]
    for prod in (None, None, 998, 999, 999):
        o = rng.choice(order_ids)
        ln = 1 + max(it[1] for it in items if it[0] == o)
        items.append([o, ln, prod, 1, money(15)])
    # two lines with a NULL price (Q01, Q14)
    for i in rng.sample(range(len(items)), 2):
        items[i][4] = None
    items.sort(key=lambda r: (r[0], r[1]))

    # payments: usually one, sometimes split in two, sometimes missing
    totals = {}
    for oid, ln, prod, qty, up in items:
        if up is not None:
            totals[oid] = totals.get(oid, Decimal(0)) + qty * up
    payments = []
    for oid, cid, ts, status in orders:
        if status == "cancelled" or oid not in totals:
            continue
        if status == "pending" and rng.random() < 0.5:
            continue   # not paid yet
        total = totals[oid]
        paid = ts + dt.timedelta(minutes=rng.randrange(1, 30))
        r = rng.random()
        if r < 0.03:
            continue   # paid order with a missing payment record
        if r < 0.12 and total > 40:
            part = money(min(Decimal(25), total / 2))
            payments.append([oid, part, "gift_card", paid])
            payments.append([oid, total - part, "card", paid + dt.timedelta(seconds=40)])
        else:
            payments.append([oid, total, rng.choice(["card", "card", "card", "paypal"]), paid])
    payments = [[i + 1, *p] for i, p in enumerate(payments)]

    # warehouse copy of orders with known differences (Q41)
    dw = [list(o) for o in orders]
    dw_ids = [o[0] for o in dw]
    gone = dw_ids[200]
    dw = [o for o in dw if o[0] != gone]                 # missing in target
    changed = next(o for o in dw if o[3] == "pending")
    changed[3] = "shipped"                               # status not updated in source copy
    dup = dw[300][:]
    dw.append(dup)                                       # duplicated row in target
    dw.append([9001, 12, T(2025, 9, 30, 12, 0, 0), "delivered"])   # extra row in target
    dw.sort(key=lambda o: o[0])

    # daily revenue summary built by "yesterday's job", stale for 2025-06-15 (Q39)
    stat = {o[0]: o[3] for o in orders}
    oday = {o[0]: o[2].date() for o in orders}
    rev, cnt = {}, {}
    for oid, ln, prod, qty, up in items:
        if stat[oid] == "cancelled" or up is None:
            continue
        rev[oday[oid]] = rev.get(oday[oid], Decimal(0)) + qty * up
    for oid, st in stat.items():
        if st != "cancelled":
            cnt.setdefault(oday[oid], set()).add(oid)
    daily = []
    for day in sorted(cnt):
        n, r = len(cnt[day]), rev.get(day, Decimal(0))
        if day == D(2025, 6, 15):
            n, r = n - 1, r - Decimal("100.00")   # job ran before the last order arrived
        daily.append([day, n, money(r)])

    TABLES.update(categories=categories, products=products, customers=customers, orders=orders,
                  order_items=items, payments=payments, orders_dw=dw, daily_revenue=daily)


# ============================================================================================
# app
# ============================================================================================
def gen_app():
    users, events, logins = [], [], []
    countries = ["US", "US", "US", "CA", "GB", "DE", "PT"]
    for uid in list(range(1, 61)) + list(range(61, 66)) + list(range(70, 80)):
        f, l = person(uid + 3)
        signup = D(2025, 3, 1) + dt.timedelta(days=rng.randrange(0, 20)) if uid % 2 == 0 \
            else D(2024, 10, 1) + dt.timedelta(days=rng.randrange(0, 120))
        users.append([uid, f"{f} {l[0]}.", rng.choice(countries), signup])
    signup_of = {u[0]: u[3] for u in users}

    seq = [0]

    def ev(uid, etype, ts):
        seq[0] += 1
        events.append([uid, etype, ts, seq[0]])

    # background events: users 1..60 in March 2025
    for uid in range(1, 61):
        signed = signup_of[uid]
        first = True
        for day_n in range(31):
            day = D(2025, 3, 1) + dt.timedelta(days=day_n)
            if day < signed:
                continue
            n_sessions = (rng.random() < 0.42) + (rng.random() < 0.15)
            if day == D(2025, 3, 20):
                n_sessions = int(rng.random() < 0.3)   # volume dip (Q42)
            for _ in range(n_sessions):
                ts = rand_ts(day, 0, 24)
                if day == D(2025, 3, 31) and ts.hour >= 14:
                    continue                               # feed stopped mid-day (freshness)
                for k in range(rng.randint(1, 14)):
                    if first and signed >= D(2025, 3, 1):
                        etype, first = "signup", False
                    else:
                        r = rng.random()
                        etype = ("page_view" if r < 0.55 else "view_product" if r < 0.84
                                 else "add_to_cart" if r < 0.95 else "purchase")
                    ev(uid, etype, ts)
                    ts += dt.timedelta(seconds=rng.randint(8, 600))
    # scripted users
    ev(70, "page_view", T(2025, 3, 3, 9, 0, 0))
    ev(70, "page_view", T(2025, 3, 3, 9, 10, 0))
    ev(70, "view_product", T(2025, 3, 3, 9, 40, 0))      # exactly 30 minutes later: same session
    ev(70, "page_view", T(2025, 3, 3, 10, 10, 1))        # 30 min 1 s: new session
    ev(70, "add_to_cart", T(2025, 3, 3, 10, 10, 1))      # same timestamp tie
    ev(71, "page_view", T(2025, 3, 4, 23, 50, 0))
    ev(71, "view_product", T(2025, 3, 5, 0, 5, 0))       # session crosses midnight
    ev(72, "page_view", T(2025, 3, 6, 15, 0, 0))         # single-event user
    for s in (0, 3, 6):                                  # chain 3 s apart
        ev(73, "add_to_cart", T(2025, 3, 7, 12, 0, s))
    ev(73, "page_view", T(2025, 3, 7, 12, 5, 0))
    ev(73, "page_view", T(2025, 3, 7, 12, 5, 0))         # identical timestamps
    ev(73, "view_product", T(2025, 3, 7, 12, 10, 0))
    ev(73, "view_product", T(2025, 3, 7, 12, 10, 5))     # exactly 5 s: duplicate
    ev(73, "view_product", T(2025, 3, 7, 12, 20, 0))
    ev(73, "view_product", T(2025, 3, 7, 12, 20, 6))     # 6 s: kept
    ev(74, "signup", T(2025, 3, 8, 10, 0, 0))
    ev(74, "page_view", T(2025, 3, 8, 10, 0, 0))         # tie on first timestamp
    ev(74, "add_to_cart", T(2025, 3, 8, 10, 20, 0))
    ev(74, "purchase", T(2025, 3, 8, 10, 20, 0))         # tie on last timestamp
    ev(75, "purchase", T(2025, 3, 10, 8, 0, 0))          # purchase before signup
    ev(75, "signup", T(2025, 3, 10, 8, 5, 0))
    ev(75, "view_product", T(2025, 3, 10, 8, 6, 0))
    ev(75, "add_to_cart", T(2025, 3, 10, 8, 9, 0))
    for etype, m in [("signup", 0), ("view_product", 2), ("view_product", 3), ("add_to_cart", 5),
                     ("add_to_cart", 6), ("purchase", 8), ("purchase", 9)]:
        ev(76, etype, T(2025, 3, 11, 19, m, 0))          # repeated steps
    for ts in (T(2025, 3, 9, 4, 30), T(2025, 3, 9, 5, 30), T(2025, 3, 10, 3, 30), T(2025, 3, 10, 4, 30)):
        ev(77, "page_view", ts)                          # around the DST switch (local midnight)
    events.sort(key=lambda e: (e[2], e[0], e[3]))
    events = [[i + 1, e[0], e[1], e[2]] for i, e in enumerate(events)]

    # logins Feb..Mar 2025: streaky behaviour for users 1..60
    for uid in range(1, 61):
        on = rng.random() < 0.5
        for day_n in range(59):
            day = D(2025, 2, 1) + dt.timedelta(days=day_n)
            on = rng.random() < (0.72 if on else 0.3)
            if on:
                for _ in range(1 + (rng.random() < 0.25)):     # sometimes twice a day
                    logins.append([uid, rand_ts(day, 6, 23)])
    for day in [3, 4, 5, 10, 11, 12, 20]:                     # user 78: two 3-day streaks tie
        logins.append([78, rand_ts(D(2025, 2, day), 8, 20)])
    for h in (8, 12, 21):                                     # user 79: three logins, one day
        logins.append([79, T(2025, 2, 14, h, 15, 0)])
    logins.sort(key=lambda r: (r[1], r[0]))
    logins = [[i + 1, *r] for i, r in enumerate(logins)]
    TABLES.update(users=users, app_events=events, logins=logins)


# ============================================================================================
# cdc
# ============================================================================================
def gen_cdc():
    raw = []   # (customer_id, email, city, updated_at)
    loads = []

    def load(row, copies=1):
        for _ in range(copies):
            loads.append(row)

    load((1, "ana@shop.test", "Lisbon", T(2025, 1, 3, 10, 0)), 2)   # exact copy loaded twice
    load((1, "ana@shop.test", "Porto", T(2025, 2, 1, 9, 0)))
    load((2, "ben@shop.test", "Seattle", T(2025, 1, 5, 8, 0)))
    load((2, "ben@shop.test", "Austin", T(2025, 3, 2, 8, 0)))        # newest city sorts first
    load((3, "cy@shop.test", "Austin", T(2025, 1, 7, 12, 0)))
    load((3, "cy.new@shop.test", "Austin", T(2025, 1, 7, 12, 0)))    # same timestamp, later load
    load((4, "dee@shop.test", "Denver", None))                       # no timestamp at all
    load((5, "eli@shop.test", "Boston", None))
    load((5, "eli@shop.test", "Chicago", T(2025, 2, 20, 16, 30)))
    load((6, "fay@shop.test", None, T(2025, 1, 9, 7, 45)), 2)        # duplicate with a NULL city
    load((7, "gus@shop.test", "Madrid", T(2025, 2, 11, 11, 0)))
    load((7, "gus@shop.test", "Leeds", T(2025, 2, 11, 11, 0)))       # tie on max timestamp
    load((None, "nobody@shop.test", "Toronto", T(2025, 2, 2, 2, 2)))  # bad record, no key
    for cid in range(8, 41):
        f, _ = person(cid + 11)
        email = f"{f.lower()}{cid}@shop.test"
        city = rng.choice(CITIES)
        ts = T(2025, 1, 1, 6) + dt.timedelta(minutes=rng.randrange(0, 60 * 24 * 30))
        for v in range(rng.choice([1, 1, 2, 2, 3])):
            if v:
                ts += dt.timedelta(minutes=rng.randrange(60 * 24, 60 * 24 * 25))
                if rng.random() < 0.6:
                    city = rng.choice([c for c in CITIES if c != city])
                else:
                    email = f"{f.lower()}.{cid}@mail.test"
            load((cid, email, city, ts), 2 if rng.random() < 0.12 else 1)
    order = list(range(len(loads)))
    # ingest order roughly follows time, with some shuffling
    keyed = sorted(order, key=lambda i: ((loads[i][3] or T(2025, 1, 15)) + dt.timedelta(
        hours=rng.randrange(0, 72)), i))
    for n, i in enumerate(keyed):
        raw.append([*loads[i], 101 + n])
    # make the scripted ingest-order facts hold regardless of the shuffle
    raw.sort(key=lambda r: r[4])

    def fix_order(match_a, match_b):
        ia = next(k for k, r in enumerate(raw) if match_a(r))
        ib = next(k for k, r in enumerate(raw) if match_b(r))
        if raw[ia][4] > raw[ib][4]:
            raw[ia][4], raw[ib][4] = raw[ib][4], raw[ia][4]
    fix_order(lambda r: r[1] == "cy@shop.test", lambda r: r[1] == "cy.new@shop.test")
    fix_order(lambda r: r[0] == 7 and r[2] == "Madrid", lambda r: r[0] == 7 and r[2] == "Leeds")
    raw.sort(key=lambda r: r[4])

    # dim_customer: the current-state table as of 2025-01-31 (target of the MERGE in Q36)
    latest = {}
    for cid, email, city, ts, ing in raw:
        if cid is None or cid > 30 or ts is None or ts > T(2025, 1, 31, 23, 59, 59):
            continue
        if cid not in latest or (ts, ing) > (latest[cid][2], latest[cid][3]):
            latest[cid] = (email, city, ts, ing)
    dim = [[cid, v[0], v[1], v[2]] for cid, v in sorted(latest.items())]

    # customer_changes: CDC log for customers 101..130, seq is the source log order
    changes = []
    s = 1000

    def change(cid, op, email, city, ts):
        nonlocal s
        s += 1
        changes.append([s, cid, op, email, city, ts])

    base = T(2025, 3, 1, 8, 0)
    change(101, "I", "hal@crm.test", "Austin", base + dt.timedelta(hours=1))
    change(101, "D", None, None, base + dt.timedelta(hours=30))
    change(101, "I", "hal@crm.test", "Denver", base + dt.timedelta(hours=150))   # insert, delete, insert
    change(102, "I", "ida@crm.test", "Boston", base + dt.timedelta(hours=2))
    change(102, "U", "ida@crm.test", "Chicago", base + dt.timedelta(hours=50))
    change(102, "D", None, None, base + dt.timedelta(hours=160))                  # ends deleted
    change(103, "I", "jo@crm.test", "Lisbon", base + dt.timedelta(hours=3))
    change(103, "U", "jo@crm.test", "Porto", T(2025, 3, 7, 10, 0, 5))
    change(103, "U", "jo@crm.test", "Madrid", T(2025, 3, 7, 10, 0, 3))   # clock skew: seq is truth
    change(104, "I", "kim@crm.test", "Leeds", T(2025, 3, 4, 9, 0))
    change(104, "U", "kim@crm.test", "Toronto", T(2025, 3, 7, 18, 0))     # late but inside lookback
    for cid in range(105, 131):
        f, _ = person(cid)
        email, city = f"{f.lower()}{cid}@crm.test", rng.choice(CITIES)
        ts = base + dt.timedelta(minutes=rng.randrange(0, 60 * 24 * 4))
        change(cid, "I", email, city, ts)
        for _ in range(rng.choice([0, 1, 1, 2, 3])):
            ts += dt.timedelta(minutes=rng.randrange(60, 60 * 24 * 3))
            if rng.random() < 0.15:
                change(cid, "D", None, None, ts)
                break
            city = rng.choice([c for c in CITIES if c != city])
            change(cid, "U", email, city, ts)
    # renumber seq by event time, keeping the scripted clock-skew pair in log order
    skew = [c for c in changes if c[1] == 103 and c[2] == "U"]
    rest = sorted([c for c in changes if c not in skew], key=lambda c: (c[5], c[1]))
    merged = list(rest)
    # insert the skew pair right after the last row before 2025-03-07 10:00
    pos = max(i for i, c in enumerate(merged) if c[5] <= T(2025, 3, 7, 10, 0, 0)) + 1
    merged[pos:pos] = skew
    for n, c in enumerate(merged):
        c[0] = 5001 + n
    # duplicate deliveries and out-of-order arrival in the file
    dups = [merged[i][:] for i in rng.sample(range(len(merged)), 5)]
    log = merged + dups
    rng.shuffle(log)
    watermark = [["customer_changes", T(2025, 3, 8, 0, 0, 0)]]

    # daily snapshots of a source table, customers 201..220, May 2025, one day missing
    snaps = []
    days = [D(2025, 5, 1) + dt.timedelta(days=i) for i in range(14)]
    days = [d for d in days if d != D(2025, 5, 8)]
    for cid in range(201, 221):
        f, _ = person(cid)
        email = f"{f.lower()}{cid}@src.test"
        city = rng.choice(CITIES)
        first_day = days[0] if cid < 216 else days[rng.randrange(1, 6)]
        for d in days:
            if d < first_day:
                continue
            if cid == 201:
                city = "Porto" if D(2025, 5, 4) <= d < D(2025, 5, 10) else "Lisbon"   # A, B, back to A
            elif cid == 202:
                email = None if d < D(2025, 5, 6) else "kai202@src.test"   # NULL to value
            elif cid == 203:
                city = "Denver" if d < D(2025, 5, 9) else "Boston"           # change right after the gap
            elif cid == 204:
                city = "Leeds"                                             # never changes
            elif d > first_day and rng.random() < 0.08:
                city = rng.choice([c for c in CITIES if c != city])
            snaps.append([d, cid, email, city])

    # customer_import: the same file loaded without a key column (Q25 deletes the copies in place)
    imp = [r[:4] for r in raw if r[0] is not None]
    imp += [r[:4] for r in raw[10:14] if r[0] is not None]   # a retried batch appended again
    TABLES.update(customers_raw=raw, customer_import=imp, customer_changes=log, etl_watermark=watermark,
                  customer_snapshots=snaps, dim_customer=dim)


# ============================================================================================
# subs
# ============================================================================================
def gen_subs():
    plans = [(1, "basic", money(10)), (2, "pro", money(25)), (3, "team", money(60))]
    price = {p[0]: p[2] for p in plans}
    subs = []

    def sub(cid, plan, start, end):
        subs.append([cid, plan, start, end])

    first_day, last_day = D(2025, 1, 1), D(2025, 6, 30)
    for cid in range(1, 111):
        start = first_day + dt.timedelta(days=int(rng.triangular(0, 170, 0)))
        plan = rng.choice([1, 1, 1, 2, 2, 3])
        r = rng.random()
        if r < 0.55:
            sub(cid, plan, start, None)
        elif r < 0.75:     # churn
            end = start + dt.timedelta(days=rng.randrange(20, 120))
            sub(cid, plan, start, end)
        elif r < 0.9:      # plan change (upgrade or downgrade) on the same day
            change = start + dt.timedelta(days=rng.randrange(25, 100))
            new = rng.choice([p for p in (1, 2, 3) if p != plan])
            sub(cid, plan, start, change)
            sub(cid, new, change, None)
        else:              # churn, then come back later
            end = start + dt.timedelta(days=rng.randrange(20, 50))
            back = end + dt.timedelta(days=rng.randrange(35, 70))
            sub(cid, plan, start, end)
            sub(cid, plan, back, None)
    # scripted
    sub(111, 1, D(2025, 3, 12), D(2025, 3, 12))                       # same-day cancel
    sub(112, 1, D(2025, 2, 1), D(2025, 3, 20))
    sub(112, 2, D(2025, 3, 15), None)                                  # overlapping plans
    sub(113, 2, D(2025, 1, 10), D(2025, 2, 15))
    sub(113, 2, D(2025, 4, 1), None)                                   # reactivation
    sub(114, 1, D(2025, 2, 1), D(2025, 3, 16))
    sub(114, 3, D(2025, 3, 16), None)                                  # mid-month upgrade
    subs.sort(key=lambda s: (s[2], s[0], s[1]))
    subs = [[i + 1, *s] for i, s in enumerate(subs)]

    invoices = []
    months = [D(2025, m, 1) for m in range(1, 7)]
    for sid, cid, plan, start, end in subs:
        for m in months:
            nxt = D(m.year + (m.month == 12), m.month % 12 + 1, 1)
            a = max(start, m)
            b = min(end, nxt) if end else nxt
            days = (b - a).days
            if days <= 0:
                continue
            amount = money(price[plan] * days / (nxt - m).days)
            invoices.append([sid, cid, m, amount])
    invoices.sort(key=lambda r: (r[2], r[1], r[0]))
    invoices = [[i + 1, *r] for i, r in enumerate(invoices)]
    TABLES.update(plans=plans, subscriptions=subs, invoices=invoices)


# ============================================================================================
# rides
# ============================================================================================
def gen_rides():
    cities = ["Austin", "Boston", "Denver", "Portland", "Seattle"]
    drivers = []
    for did in range(1, 31):
        f, l = person(did + 20)
        drivers.append([did, f"{f} {l}", cities[did % len(cities)]])
    drivers.append([31, "Rae Moreau", "Tucson"])     # new market, one trip so far
    trips = []
    for _ in range(2400):
        d = rng.choice(drivers[:30])
        day = D(2025, 1, 1) + dt.timedelta(days=rng.randrange(0, 31))
        req = rand_ts(day, 0, 24)
        if rng.random() < 0.07:
            trips.append([d[0], d[2], "cancelled", req, None, None, None])
            continue
        pick = req + dt.timedelta(seconds=rng.randint(90, 900))
        mins = max(3.0, rng.lognormvariate(2.7, 0.45))
        drop = pick + dt.timedelta(seconds=int(mins * 60))
        fare = money(2.5 + mins * 1.1)
        trips.append([d[0], d[2], "completed", req, pick, drop, fare])
    # completed trips with a missing drop-off time (sensor gap)
    for i in rng.sample(range(len(trips)), 4):
        if trips[i][2] == "completed":
            trips[i][5] = None
    trips.append([31, "Tucson", "completed", T(2025, 1, 20, 9, 0), T(2025, 1, 20, 9, 6),
                  T(2025, 1, 20, 9, 24, 30), money(22.15)])
    trips.sort(key=lambda t: (t[3], t[0]))
    trips = [[i + 1, *t] for i, t in enumerate(trips)]

    shifts = []
    for did in range(1, 31):
        for day_n in sorted(rng.sample(range(14), 7)):
            day = D(2025, 1, 1) + dt.timedelta(days=day_n)
            start = T(day.year, day.month, day.day, rng.randrange(5, 15), rng.choice([0, 15, 30, 45]))
            end = start + dt.timedelta(minutes=rng.randrange(4 * 60, 9 * 60, 15))
            shifts.append([did, start, end])
            if rng.random() < 0.12:   # second app login that overlaps the first shift
                s2 = start + dt.timedelta(minutes=rng.randrange(60, 240, 15))
                shifts.append([did, s2, s2 + dt.timedelta(minutes=rng.randrange(60, 300, 15))])
    # scripted: overlap, touching and nested shifts for driver 1 on 2025-01-20
    shifts += [
        [1, T(2025, 1, 20, 8, 0), T(2025, 1, 20, 12, 0)],
        [1, T(2025, 1, 20, 11, 0), T(2025, 1, 20, 15, 0)],    # overlaps
        [1, T(2025, 1, 20, 15, 0), T(2025, 1, 20, 18, 0)],    # touches
        [1, T(2025, 1, 21, 8, 0), T(2025, 1, 21, 18, 0)],
        [1, T(2025, 1, 21, 10, 0), T(2025, 1, 21, 12, 0)],    # nested
        [1, T(2025, 1, 21, 19, 0), T(2025, 1, 21, 21, 0)],    # separate block
    ]
    shifts.sort(key=lambda s: (s[1], s[0]))
    shifts = [[i + 1, *s] for i, s in enumerate(shifts)]
    TABLES.update(drivers=drivers, trips=trips, shifts=shifts)


# ============================================================================================
# output
# ============================================================================================
def fmt(v):
    if v is None:
        return ""
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, dt.date):
        return v.isoformat()
    return str(v)


def write():
    for name, cols in SCHEMA.items():
        rows = TABLES[name]
        with open(OUT / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
            w.writerow([c for c, _ in cols])
            for r in rows:
                assert len(r) == len(cols), (name, r)
                w.writerow([fmt(v) for v in r])
    create = []
    for ds, tables in DATASET.items():
        create.append(f"-- {ds}")
        for t in tables:
            cols = ",\n".join(f"    {c} {ty}" for c, ty in SCHEMA[t])
            create.append(f"CREATE OR REPLACE TABLE {t} (\n{cols}\n);")
    schema = "\n".join(create) + "\n"
    header = "-- Generated by data/generate.py. Do not edit by hand.\n"
    (OUT / "schema.sql").write_text(header + "-- Empty tables only (used by the tests for small fixtures).\n" + schema)
    copies = []
    for ds, tables in DATASET.items():
        for t in tables:
            # quote='"' and strict NULL handling: an empty field is NULL, "shipped " keeps its space
            copies.append(f"COPY {t} FROM 'data/{t}.csv' (HEADER, NULL '');")
    (OUT / "load.sql").write_text(
        header + "-- Run from the repository root:  duckdb practice.duckdb < data/load.sql\n"
        + schema + "\n" + "\n".join(copies) + "\n")


def main():
    global OUT
    if "--out" in sys.argv:
        OUT = pathlib.Path(sys.argv[sys.argv.index("--out") + 1])
        OUT.mkdir(parents=True, exist_ok=True)
    gen_shop()
    gen_app()
    gen_cdc()
    gen_subs()
    gen_rides()
    write()
    total = sum((OUT / f"{t}.csv").stat().st_size for t in SCHEMA)
    for ds, tables in DATASET.items():
        print(f"{ds:6s}", ", ".join(f"{t}={len(TABLES[t])}" for t in tables))
    print(f"total CSV size: {total / 1024:.0f} KB")


if __name__ == "__main__":
    main()
