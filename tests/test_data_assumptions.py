"""Assumptions about the practice data that the book states in words.

Each exercise text says what the data guarantees (no NULL keys, every order has lines,
valid intervals, ...). These tests fail if a change to data/generate.py breaks one of
those statements, so the text and the data cannot drift apart.
Test names carry the review triage row id (g16, g17, ...) that asked for the assumption.
"""
from helpers import simple


def count(con, sql):
    return simple(con, sql)[0][0]


# G17, G18: Q06, Q10 ------------------------------------------------------------------------
def test_g17_g18_orders_have_no_null_customer_or_timestamp(full):
    assert count(full, """SELECT COUNT(*) FROM orders
                          WHERE customer_id IS NULL OR order_ts IS NULL""") == 0


# G16: the chapter 3 'not cancelled' rule ---------------------------------------------------
def test_g16_no_dirty_variant_of_cancelled(full):
    # lower(trim(status)) = 'cancelled' only when status is exactly 'cancelled'
    assert count(full, """SELECT COUNT(*) FROM orders
                          WHERE lower(trim(status)) = 'cancelled'
                            AND status <> 'cancelled'""") == 0
    assert count(full, """SELECT COUNT(*) FROM orders
                          WHERE lower(trim(status)) LIKE '%cancel%'
                            AND status <> 'cancelled'""") == 0
    assert count(full, "SELECT COUNT(*) FROM orders WHERE status IS NULL") == 0


def test_g16_status_values_are_the_ones_the_book_lists(full):
    got = {r[0] for r in simple(full, "SELECT DISTINCT status FROM orders")}
    assert got == {"delivered", "shipped", "cancelled", "pending", "Delivered", "shipped ",
                   "on_hold"}


# G19: Q39 ----------------------------------------------------------------------------------
def test_g19_every_order_has_a_line(full):
    assert count(full, """SELECT COUNT(*) FROM orders AS o
                          WHERE NOT EXISTS (SELECT 1 FROM order_items AS oi
                                            WHERE oi.order_id = o.order_id)""") == 0


# G40: Q20 ----------------------------------------------------------------------------------
def test_g40_no_completed_trip_ends_before_pickup(full):
    assert count(full, """SELECT COUNT(*) FROM trips
                          WHERE status = 'completed' AND dropoff_at < pickup_at""") == 0


def test_g21_no_fractional_seconds_in_trip_and_event_times(full):
    for table, cols in [("trips", ["requested_at", "pickup_at", "dropoff_at"]),
                        ("app_events", ["event_time"])]:
        cond = " OR ".join(f"{c} <> date_trunc('second', {c})" for c in cols)
        assert count(full, f"SELECT COUNT(*) FROM {table} WHERE {cond}") == 0, table


# G48: Q34 ----------------------------------------------------------------------------------
def test_g48_no_shift_with_null_or_reversed_times(full):
    assert count(full, """SELECT COUNT(*) FROM shifts
                          WHERE shift_start IS NULL OR shift_end IS NULL
                             OR shift_end < shift_start""") == 0


# G47: Q02 ----------------------------------------------------------------------------------
def test_g47_no_customer_id_has_two_names(full):
    assert count(full, """SELECT COUNT(*) FROM (SELECT customer_id FROM customers
                          GROUP BY customer_id
                          HAVING COUNT(DISTINCT customer_name) > 1) AS d""") == 0


# G46: Q35 ----------------------------------------------------------------------------------
def test_g46_etl_watermark_has_exactly_one_row_per_table(full):
    assert count(full, """SELECT COUNT(*) FROM (SELECT table_name FROM etl_watermark
                          GROUP BY table_name HAVING COUNT(*) <> 1) AS d""") == 0
    assert count(full, "SELECT COUNT(*) FROM etl_watermark WHERE table_name IS NULL") == 0
    assert count(full, """SELECT COUNT(*) FROM etl_watermark
                          WHERE table_name = 'customer_changes'""") == 1


# G4: Q38 -----------------------------------------------------------------------------------
GAP_DAYS = {"2025-05-08"}                       # no snapshot at all was taken that day


def test_g4_snapshot_calendar_has_only_the_known_gap_day(full):
    missing = simple(full, """
        SELECT CAST(d AS DATE) FROM generate_series(
            (SELECT MIN(snapshot_date) FROM customer_snapshots),
            (SELECT MAX(snapshot_date) FROM customer_snapshots),
            INTERVAL '1 day') AS t(d)
        WHERE CAST(d AS DATE) NOT IN (SELECT snapshot_date FROM customer_snapshots)""")
    assert {r[0] for r in missing} == GAP_DAYS


def test_g4_no_customer_disappears_from_the_snapshots(full):
    # once a customer appears, they are on every later snapshot, including the last one
    assert count(full, """
        WITH days AS (SELECT DISTINCT snapshot_date FROM customer_snapshots),
        first_seen AS (SELECT customer_id, MIN(snapshot_date) AS first_day
                       FROM customer_snapshots GROUP BY customer_id)
        SELECT COUNT(*)
        FROM first_seen AS f
        JOIN days AS d ON d.snapshot_date >= f.first_day
        WHERE NOT EXISTS (SELECT 1 FROM customer_snapshots AS s
                          WHERE s.customer_id = f.customer_id
                            AND s.snapshot_date = d.snapshot_date)""") == 0


# G14: Q13 ----------------------------------------------------------------------------------
def test_g14_product_names_unique_within_category(full):
    assert count(full, """SELECT COUNT(*) FROM (SELECT category_id, product_name
                          FROM products GROUP BY category_id, product_name
                          HAVING COUNT(*) > 1) AS d""") == 0


# G15: Q12 ----------------------------------------------------------------------------------
def test_g15_category_tree_is_shallower_than_the_depth_limit(full):
    depth = count(full, """
        WITH RECURSIVE tree AS (
            SELECT category_id, 1 AS depth FROM categories WHERE parent_id IS NULL
            UNION ALL
            SELECT c.category_id, t.depth + 1 FROM categories AS c
            JOIN tree AS t ON c.parent_id = t.category_id WHERE t.depth < 20)
        SELECT MAX(depth) FROM tree""")
    assert depth < 10
