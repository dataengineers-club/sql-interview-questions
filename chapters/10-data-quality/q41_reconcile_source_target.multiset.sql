-- Companion check: how many times each full row appears in
-- source and target. Rows whose counts differ are returned,
-- so a duplicated row is caught even when the totals match.
-- GROUP BY treats NULLs as equal, so the check is NULL-safe.
WITH both_sides AS (
    SELECT
        order_id, customer_id, order_ts, status,
        1 AS in_source,
        0 AS in_target
    FROM orders
    UNION ALL
    SELECT
        order_id, customer_id, order_ts, status,
        0 AS in_source,
        1 AS in_target
    FROM orders_dw
)
SELECT
    order_id,
    customer_id,
    order_ts,
    status,
    SUM(in_source) AS source_rows,
    SUM(in_target) AS target_rows
FROM both_sides
GROUP BY order_id, customer_id, order_ts, status
HAVING SUM(in_source) <> SUM(in_target)
ORDER BY order_id, order_ts, status;
