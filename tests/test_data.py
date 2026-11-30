"""The generator is deterministic and the data contains the edge cases the book relies on."""
import filecmp
import subprocess
import sys

from helpers import DATA, simple


def test_generator_is_deterministic(tmp_path):
    subprocess.run([sys.executable, str(DATA / "generate.py"), "--out", str(tmp_path)],
                   check=True, capture_output=True)
    files = sorted(p.name for p in DATA.glob("*.csv")) + ["schema.sql", "load.sql"]
    match, mismatch, errors = filecmp.cmpfiles(DATA, tmp_path, files, shallow=False)
    assert mismatch == [] and errors == []


def test_data_is_small():
    assert sum(p.stat().st_size for p in DATA.glob("*.csv")) < 3 * 1024 * 1024


def test_edge_cases_are_present_in_the_data(full):
    one = lambda sql: simple(full, sql)[0][0]  # noqa: E731
    # shop
    assert one("SELECT COUNT(*) FROM order_items WHERE product_id IS NULL") >= 1
    assert one("SELECT COUNT(*) FROM order_items WHERE unit_price IS NULL") >= 1
    assert one("SELECT COUNT(*) FROM orders WHERE status <> TRIM(status)") >= 1
    assert one("""SELECT COUNT(*) FROM order_items oi
                  LEFT JOIN products p ON p.product_id = oi.product_id
                  WHERE oi.product_id IS NOT NULL AND p.product_id IS NULL""") >= 1
    assert one("""SELECT COUNT(*) FROM (SELECT order_id FROM payments
                  GROUP BY order_id HAVING COUNT(*) > 1)""") >= 1
    assert one("SELECT COUNT(*) FROM orders WHERE CAST(order_ts AS TIME) = TIME '00:00:00'") >= 1
    assert one("""SELECT COUNT(*) FROM categories c
                  WHERE parent_id IS NOT NULL
                    AND NOT EXISTS (SELECT 1 FROM categories p WHERE p.category_id = c.parent_id)""") == 1
    # app: an exact 30 minute gap, identical timestamps, the DST night
    assert one("""SELECT COUNT(*) FROM (SELECT event_time - LAG(event_time) OVER
                  (PARTITION BY user_id ORDER BY event_time, event_id) AS gap FROM app_events)
                  WHERE gap = INTERVAL '30 minutes'""") >= 1
    assert one("""SELECT COUNT(*) FROM (SELECT user_id, event_time FROM app_events
                  GROUP BY ALL HAVING COUNT(*) > 1)""") >= 1
    assert one("""SELECT COUNT(*) FROM app_events
                  WHERE event_time BETWEEN TIMESTAMP '2025-03-09 04:00' AND TIMESTAMP '2025-03-09 08:00'""") >= 2
    # cdc: duplicate deliveries, NULL timestamps, a row without a key
    assert one("SELECT COUNT(*) - COUNT(DISTINCT seq) FROM customer_changes") >= 1
    assert one("SELECT COUNT(*) FROM customers_raw WHERE updated_at IS NULL") >= 1
    assert one("SELECT COUNT(*) FROM customers_raw WHERE customer_id IS NULL") == 1
    # subs: open-ended, same-day cancel, overlap
    assert one("SELECT COUNT(*) FROM subscriptions WHERE end_date IS NULL") >= 1
    assert one("SELECT COUNT(*) FROM subscriptions WHERE end_date = start_date") >= 1
    # rides: touching and nested shifts, a one-trip city
    assert one("""SELECT COUNT(*) FROM shifts a JOIN shifts b
                  ON a.driver_id = b.driver_id AND a.shift_end = b.shift_start""") >= 1
    assert one("""SELECT COUNT(*) FROM shifts a JOIN shifts b ON a.driver_id = b.driver_id
                  AND a.shift_id <> b.shift_id
                  AND b.shift_start > a.shift_start AND b.shift_end < a.shift_end""") >= 1
    assert one("SELECT COUNT(*) FROM (SELECT city FROM trips GROUP BY city HAVING COUNT(*) = 1)") == 1
