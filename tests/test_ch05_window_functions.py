"""Chapter 5 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


def catalog(db, cats, prods):
    add(db, "categories", *[dict(category_id=i, category_name=n) for i, n in cats])
    add(db, "products", *[dict(product_id=i, product_name=n, category_id=c) for i, n, c in prods])


def sell(db, sales, day="2025-03-01 10:00:00"):
    """sales: list of (product_id, quantity, unit_price); one order per sale."""
    for n, (pid, qty, price) in enumerate(sales, 1):
        add(db, "orders", dict(order_id=n, customer_id=1, order_ts=day, status="delivered"))
        add(db, "order_items", dict(order_id=n, line_no=1, product_id=pid, quantity=qty, unit_price=price))


def day_orders(db, rows):
    """rows: list of (order_ts, unit_price); one order with one line each."""
    for n, (ts, price) in enumerate(rows, 1):
        add(db, "orders", dict(order_id=n, customer_id=1, order_ts=ts, status="delivered"))
        add(db, "order_items", dict(order_id=n, line_no=1, product_id=1, quantity=1, unit_price=price))


# Q13 ---------------------------------------------------------------------------------------
def test_q13_ties_and_a_single_product_category(db):
    catalog(db, [(1, "X"), (2, "Y")], [(1, "P1", 1), (2, "P2", 1), (3, "P3", 1), (4, "Q1", 2)])
    sell(db, [(1, 5, 1), (2, 5, 1), (3, 3, 1), (4, 2, 1)])
    # category, product, units, ROW_NUMBER, RANK, DENSE_RANK
    assert simple(db, read_sql("Q13")) == [
        ("X", "P1", 5, 1, 1, 1),
        ("X", "P2", 5, 2, 1, 1),
        ("X", "P3", 3, 3, 3, 2),
        ("Y", "Q1", 2, 1, 1, 1),
    ]


# Q14 ---------------------------------------------------------------------------------------
def test_q14_duplicate_days_and_null_revenue(db):
    day_orders(db, [("2025-03-01 09:00:00", 10), ("2025-03-01 17:00:00", 20),
                    ("2025-03-02 12:00:00", None), ("2025-03-03 08:00:00", 5)])
    assert simple(db, read_sql("Q14")) == [
        ("2025-03-01", 30.0, 30.0),
        ("2025-03-02", 0.0, 30.0),     # only an unknown price: counts as 0
        ("2025-03-03", 5.0, 35.0),
    ]


def test_q14_wrong_query_repeats_days(db):
    day_orders(db, [("2025-03-01 09:00:00", 10), ("2025-03-01 17:00:00", 20),
                    ("2025-03-03 08:00:00", 5)])
    # one row per order line; both March 1 lines already show the full day
    assert simple(db, read_sql("Q14", "wrong")) == [
        ("2025-03-01", 30.0), ("2025-03-01", 30.0), ("2025-03-03", 35.0)]


# Q15 ---------------------------------------------------------------------------------------
def top3_fixture(db):
    catalog(db, [(1, "X"), (2, "Y")],
            [(1, "A", 1), (2, "B", 1), (3, "C", 1), (4, "D", 1), (5, "E", 1), (6, "F", 1),
             (7, "G", 1), (8, "Solo", 2), (9, "Duo", 2)])
    sell(db, [(1, 1, 100), (2, 1, 90), (3, 1, 50), (4, 1, 50), (5, 1, 50), (6, 1, 50),
              (7, 1, 40), (8, 1, 30), (9, 1, 20)])


EXPECTED_TOP3 = [
    ("X", "A", 100.0, 1), ("X", "B", 90.0, 2),
    ("X", "C", 50.0, 3), ("X", "D", 50.0, 3), ("X", "E", 50.0, 3), ("X", "F", 50.0, 3),
    ("Y", "Solo", 30.0, 1), ("Y", "Duo", 20.0, 2),
]


def test_q15_four_way_tie_at_rank_three_and_small_category(db):
    top3_fixture(db)
    assert simple(db, read_sql("Q15")) == EXPECTED_TOP3


def test_q15_portable_handles_the_same_ties(db):
    top3_fixture(db)
    assert simple(db, read_sql("Q15", "portable")) == EXPECTED_TOP3


# Q16 ---------------------------------------------------------------------------------------
def test_q16_spine_fills_gaps_and_february_first_has_a_full_window(db):
    day_orders(db, [("2025-01-27 10:00:00", 70), ("2025-02-03 10:00:00", 140)])
    rows = simple(db, read_sql("Q16"))
    assert len(rows) == 28                     # every day of February, gaps included
    got = {r[0]: r for r in rows}
    assert got["2025-02-01"] == ("2025-02-01", 0.0, 10.0)    # Jan 26..Feb 1 = 70 / 7
    assert got["2025-02-02"] == ("2025-02-02", 0.0, 10.0)
    assert got["2025-02-03"] == ("2025-02-03", 140.0, 20.0)  # Jan 28..Feb 3, Jan 27 left
    assert got["2025-02-10"] == ("2025-02-10", 0.0, 0.0)     # Feb 4..10 all empty


# Q17 ---------------------------------------------------------------------------------------
def test_q17_first_month_zero_month_and_missing_month(db):
    day_orders(db, [("2025-01-10 10:00:00", 100), ("2025-03-10 10:00:00", 50)])
    # February has no orders at all: the spine adds it as 0
    assert simple(db, read_sql("Q17")) == [
        ("2025-01-01", 100.0, None, None),
        ("2025-02-01", 0.0, 100.0, -100.0),
        ("2025-03-01", 50.0, 0.0, None),       # growth from 0 is undefined
    ]


# Q18 ---------------------------------------------------------------------------------------
def test_q18_zero_total_and_rounding(db):
    catalog(db, [(1, "X"), (2, "Z")], [(1, "A", 1), (2, "B", 1), (3, "C", 1), (4, "Free", 2)])
    sell(db, [(1, 1, 10), (2, 1, 10), (3, 1, 10), (4, 1, 0)])
    rows = simple(db, read_sql("Q18"))
    assert rows == [
        ("X", "A", 10.0, 33.3), ("X", "B", 10.0, 33.3), ("X", "C", 10.0, 33.3),
        ("Z", "Free", 0.0, None),              # no division by zero
    ]
    # rounded shares do not have to add up to exactly 100
    assert round(sum(r[3] for r in rows if r[0] == "X"), 1) == 99.9


# Q19 ---------------------------------------------------------------------------------------
def events_fixture(db):
    add(db, "app_events",
        dict(event_id=1, user_id=1, event_type="signup", event_time="2025-03-01 10:00:00"),
        dict(event_id=2, user_id=1, event_type="page_view", event_time="2025-03-01 10:00:00"),
        dict(event_id=3, user_id=1, event_type="add_to_cart", event_time="2025-03-01 10:20:00"),
        dict(event_id=4, user_id=1, event_type="purchase", event_time="2025-03-01 10:20:00"),
        dict(event_id=5, user_id=2, event_type="page_view", event_time="2025-03-02 08:00:00"))


def test_q19_ties_use_event_id_and_single_event_user(db):
    events_fixture(db)
    assert simple(db, read_sql("Q19")) == [
        (1, "signup", "2025-03-01 10:00:00", "purchase", "2025-03-01 10:20:00"),
        (2, "page_view", "2025-03-02 08:00:00", "page_view", "2025-03-02 08:00:00"),
    ]


def test_q19_wrong_last_value_returns_the_current_row(db):
    events_fixture(db)
    assert simple(db, read_sql("Q19", "wrong")) == [
        (1, "signup", "add_to_cart"), (1, "signup", "page_view"),
        (1, "signup", "purchase"), (1, "signup", "signup"),
        (2, "page_view", "page_view"),
    ]


# Q20 ---------------------------------------------------------------------------------------
def test_q20_even_count_null_durations_and_one_trip_city(db):
    t = "2025-01-05 "
    add(db, "trips",
        dict(trip_id=1, city="A", status="completed", pickup_at=t + "10:00:00", dropoff_at=t + "10:10:00"),
        dict(trip_id=2, city="A", status="completed", pickup_at=t + "11:00:00", dropoff_at=t + "11:20:00"),
        dict(trip_id=3, city="A", status="completed", pickup_at=t + "12:00:00", dropoff_at=None),
        dict(trip_id=4, city="A", status="cancelled", pickup_at=None, dropoff_at=None),
        dict(trip_id=5, city="B", status="completed", pickup_at=t + "09:00:00", dropoff_at=t + "09:07:30"))
    # A: median of 10 and 20 is 15; p90 = 10 + 0.9 * (20 - 10) = 19
    assert simple(db, read_sql("Q20")) == [("A", 2, 15.0, 19.0), ("B", 1, 7.5, 7.5)]
