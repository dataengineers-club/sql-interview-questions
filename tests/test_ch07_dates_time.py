"""Chapter 7 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


def orders_at(db, *timestamps, status="delivered"):
    for n, ts in enumerate(timestamps, 1):
        add(db, "orders", dict(order_id=n, customer_id=1, order_ts=ts, status=status))


# Q26 ---------------------------------------------------------------------------------------
def test_q26_midnight_orders_and_the_week_across_new_year(db):
    orders_at(db,
              "2025-12-22 00:00:00",   # first second of the window: included
              "2025-12-31 23:59:59",   # last second of the year
              "2026-01-01 00:00:00",   # midnight belongs to the new day
              "2026-01-05 00:00:00")   # end of the window is exclusive
    assert simple(db, read_sql("Q26")) == [
        ("day", "2025-12-22", 1), ("day", "2025-12-31", 1), ("day", "2026-01-01", 1),
        ("month", "2025-12-01", 2), ("month", "2026-01-01", 1),
        ("week (Monday)", "2025-12-22", 1), ("week (Monday)", "2025-12-29", 2),
        ("week (Sunday)", "2025-12-21", 1), ("week (Sunday)", "2025-12-28", 2),
    ]


# Q27 ---------------------------------------------------------------------------------------
def test_q27_range_with_no_orders_is_all_zeros(db):
    rows = simple(db, read_sql("Q27"))
    assert len(rows) == 28 and all(r[1] == 0 for r in rows)


def test_q27_start_and_end_dates_are_inclusive(db):
    orders_at(db, "2025-02-01 00:00:00", "2025-02-28 23:00:00", "2025-03-01 00:00:00")
    rows = simple(db, read_sql("Q27"))
    assert rows[0] == ("2025-02-01", 1)
    assert rows[-1] == ("2025-02-28", 1)
    assert sum(r[1] for r in rows) == 2       # March 1 is outside the range


# Q28 ---------------------------------------------------------------------------------------
DST = [
    "2025-03-09 04:30:00",   # 23:30 EST on Mar 8
    "2025-03-09 05:30:00",   # 00:30 EST on Mar 9
    "2025-03-10 03:30:00",   # 23:30 EDT on Mar 9 (clocks moved forward, UTC-4 now)
    "2025-03-10 04:30:00",   # 00:30 EDT on Mar 10
]
EXPECTED_DST = [
    ("2025-03-08", 0, 1),
    ("2025-03-09", 2, 2),
    ("2025-03-10", 2, 1),
]


def test_q28_daylight_saving_day_and_events_near_midnight(db):
    add(db, "app_events", *[dict(event_id=i, user_id=1, event_type="page_view", event_time=t)
                            for i, t in enumerate(DST, 1)])
    assert simple(db, read_sql("Q28")) == EXPECTED_DST


def test_q28_does_not_depend_on_the_session_time_zone(db):
    db.execute("SET TimeZone = 'Asia/Tokyo'")
    add(db, "app_events", *[dict(event_id=i, user_id=1, event_type="page_view", event_time=t)
                            for i, t in enumerate(DST, 1)])
    assert simple(db, read_sql("Q28")) == EXPECTED_DST


# Q29 ---------------------------------------------------------------------------------------
def test_q29_open_ended_same_day_cancel_and_overlapping_plans(db):
    add(db, "subscriptions",
        dict(subscription_id=1, customer_id=1, plan_id=1, start_date="2025-02-01", end_date=None),
        dict(subscription_id=2, customer_id=2, plan_id=1, start_date="2025-03-12", end_date="2025-03-12"),
        dict(subscription_id=3, customer_id=3, plan_id=1, start_date="2025-03-01", end_date="2025-03-20"),
        dict(subscription_id=4, customer_id=3, plan_id=2, start_date="2025-03-15", end_date=None),
        dict(subscription_id=5, customer_id=4, plan_id=1, start_date="2025-03-10", end_date="2025-03-12"))
    got = dict(simple(db, read_sql("Q29")))
    assert len(got) == 31
    assert got["2025-03-01"] == 2     # customers 1 and 3
    assert got["2025-03-10"] == 3     # customer 4 starts
    assert got["2025-03-11"] == 3
    assert got["2025-03-12"] == 2     # end_date is exclusive; customer 2 never counts
    assert got["2025-03-16"] == 2     # customer 3 has two plans, counted once
    assert got["2025-03-31"] == 2
