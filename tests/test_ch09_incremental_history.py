"""Chapter 9 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, run, simple


def change(db, seq, cid, op, email, city, ts):
    add(db, "customer_changes", dict(seq=seq, customer_id=cid, op=op, email=email, city=city, changed_at=ts))


# Q35 ---------------------------------------------------------------------------------------
def test_q35_lookback_catches_late_rows_and_duplicates_collapse(db):
    add(db, "etl_watermark", dict(table_name="customer_changes", last_loaded_at="2025-03-08 00:00:00"))
    change(db, 1, 1, "U", "a@x.test", "Rome", "2025-03-06 12:00:00")    # older than the lookback
    change(db, 2, 2, "U", "b@x.test", "Oslo", "2025-03-07 18:00:00")    # late, inside the lookback
    change(db, 3, 2, "U", "b@x.test", "Bergen", "2025-03-08 10:00:00")  # newer change wins
    change(db, 4, 3, "I", "c@x.test", "Paris", "2025-03-08 09:00:00")
    change(db, 4, 3, "I", "c@x.test", "Paris", "2025-03-08 09:00:00")   # delivered twice
    assert simple(db, read_sql("Q35")) == [
        (3, 2, "U", "b@x.test", "Bergen", "2025-03-08 10:00:00"),
        (4, 3, "I", "c@x.test", "Paris", "2025-03-08 09:00:00"),
    ]


def test_q35_late_row_inside_lookback_is_picked_up(db):
    add(db, "etl_watermark", dict(table_name="customer_changes", last_loaded_at="2025-03-08 00:00:00"))
    change(db, 2, 2, "U", "b@x.test", "Oslo", "2025-03-07 18:00:00")
    assert simple(db, read_sql("Q35")) == [(2, 2, "U", "b@x.test", "Oslo", "2025-03-07 18:00:00")]


# Q36 ---------------------------------------------------------------------------------------
STATE = "SELECT * FROM dim_customer ORDER BY customer_id"


def merge_fixture(db):
    add(db, "dim_customer",
        dict(customer_id=1, email="a@x.test", city="Rome", updated_at="2025-01-01 00:00:00"),
        dict(customer_id=2, email="b@x.test", city="Oslo", updated_at="2025-01-01 00:00:00"))
    add(db, "customers_raw",
        dict(customer_id=1, email="a@x.test", city="Rome", updated_at="2025-02-01 00:00:00", ingest_id=1),
        dict(customer_id=1, email="a@x.test", city="Milan", updated_at="2025-02-02 00:00:00", ingest_id=2),
        dict(customer_id=2, email="b@x.test", city="Oslo", updated_at="2025-02-05 00:00:00", ingest_id=3),
        dict(customer_id=3, email="c@x.test", city="Paris", updated_at="2025-02-03 00:00:00", ingest_id=4),
        dict(customer_id=None, email="z@x.test", city="Nowhere", updated_at="2025-02-03 00:00:00", ingest_id=5))


EXPECTED_DIM = [
    (1, "a@x.test", "Milan", "2025-02-02 00:00:00"),   # duplicate source keys: latest row used
    (2, "b@x.test", "Oslo", "2025-01-01 00:00:00"),    # same values: not touched
    (3, "c@x.test", "Paris", "2025-02-03 00:00:00"),   # new key inserted; the NULL key is skipped
]


def test_q36_duplicate_and_null_source_keys(db):
    merge_fixture(db)
    run(db, read_sql("Q36"))
    assert simple(db, STATE) == EXPECTED_DIM


def test_q36_second_run_changes_nothing(db):
    merge_fixture(db)
    run(db, read_sql("Q36"))
    _, second = run(db, read_sql("Q36"))
    assert second == [(0,)]
    assert simple(db, STATE) == EXPECTED_DIM


# Q37 ---------------------------------------------------------------------------------------
def test_q37_insert_delete_insert_and_out_of_order_rows(db):
    change(db, 3, 1, "I", "a@x.test", "Denver", "2025-03-03 09:00:00")
    change(db, 1, 1, "I", "a@x.test", "Austin", "2025-03-01 09:00:00")
    change(db, 2, 1, "D", None, None, "2025-03-02 09:00:00")
    change(db, 12, 2, "U", "b@x.test", "Madrid", "2025-03-07 10:00:03")   # clock says earlier...
    change(db, 10, 2, "I", "b@x.test", "Lisbon", "2025-03-07 09:00:00")
    change(db, 11, 2, "U", "b@x.test", "Porto", "2025-03-07 10:00:05")    # ...but seq says later
    change(db, 20, 3, "I", "c@x.test", "Leeds", "2025-03-01 09:00:00")
    change(db, 21, 3, "D", None, None, "2025-03-04 09:00:00")
    assert simple(db, read_sql("Q37")) == [
        (1, "a@x.test", "Denver", 3),
        (2, "b@x.test", "Madrid", 12),
    ]


# Q38 ---------------------------------------------------------------------------------------
def test_q38_back_to_old_value_null_to_value_and_missing_day(db):
    rows = [
        ("2025-05-01", 1, "e1", "Lisbon"), ("2025-05-02", 1, "e1", "Porto"),
        ("2025-05-03", 1, "e1", "Lisbon"),                                 # back to the old value
        ("2025-05-01", 2, None, "Rome"), ("2025-05-02", 2, "x@y.test", "Rome"),  # NULL to value
        ("2025-05-01", 3, "e3", "Denver"),                                 # no snapshot on May 2
        ("2025-05-03", 3, "e3", "Denver"), ("2025-05-04", 3, "e3", "Boston"),
    ]
    add(db, "customer_snapshots", *[dict(snapshot_date=d, customer_id=c, email=e, city=ci)
                                    for d, c, e, ci in rows])
    assert simple(db, read_sql("Q38")) == [
        (1, "e1", "Lisbon", "2025-05-01", "2025-05-02", False),
        (1, "e1", "Porto", "2025-05-02", "2025-05-03", False),
        (1, "e1", "Lisbon", "2025-05-03", None, True),
        (2, None, "Rome", "2025-05-01", "2025-05-02", False),
        (2, "x@y.test", "Rome", "2025-05-02", None, True),
        (3, "e3", "Denver", "2025-05-01", "2025-05-04", False),
        (3, "e3", "Boston", "2025-05-04", None, True),
    ]


# Q39 ---------------------------------------------------------------------------------------
DAILY = "SELECT * FROM daily_revenue ORDER BY order_date"


def test_q39_rebuild_twice_gives_the_same_table(db):
    add(db, "daily_revenue",
        dict(order_date="2025-06-14", orders=1, revenue=10),
        dict(order_date="2025-06-15", orders=1, revenue=5))           # stale
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts="2025-06-15 09:00:00", status="delivered"),
        dict(order_id=2, customer_id=2, order_ts="2025-06-15 23:59:59", status="shipped"),
        dict(order_id=3, customer_id=3, order_ts="2025-06-15 12:00:00", status="cancelled"),
        dict(order_id=4, customer_id=4, order_ts="2025-06-16 00:00:00", status="delivered"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=1, quantity=1, unit_price=20),
        dict(order_id=2, line_no=1, product_id=1, quantity=2, unit_price=10),
        dict(order_id=2, line_no=2, product_id=1, quantity=1, unit_price=10),
        dict(order_id=3, line_no=1, product_id=1, quantity=1, unit_price=999),
        dict(order_id=4, line_no=1, product_id=1, quantity=1, unit_price=999))
    expected = [("2025-06-14", 1, 10.0), ("2025-06-15", 2, 50.0)]
    run(db, read_sql("Q39"))
    assert simple(db, DAILY) == expected
    run(db, read_sql("Q39"))
    assert simple(db, DAILY) == expected


def test_q39_empty_source_day_leaves_no_row(db):
    add(db, "daily_revenue",
        dict(order_date="2025-06-14", orders=1, revenue=10),
        dict(order_date="2025-06-15", orders=3, revenue=99))
    run(db, read_sql("Q39"))
    assert simple(db, DAILY) == [("2025-06-14", 1, 10.0)]
