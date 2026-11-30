-- Rows that differ between the source orders table and the
-- warehouse copy. EXCEPT runs in both directions; it compares
-- NULLs as equal, but it works on sets, so a row duplicated in
-- the target is not reported. The multiset companion query
-- compares how often each row appears and catches that.
WITH missing_in_target AS (
    SELECT order_id, customer_id, order_ts, status FROM orders
    EXCEPT
    SELECT order_id, customer_id, order_ts, status FROM orders_dw
),
unexpected_in_target AS (
    SELECT order_id, customer_id, order_ts, status FROM orders_dw
    EXCEPT
    SELECT order_id, customer_id, order_ts, status FROM orders
)
SELECT
    'missing in target' AS difference,
    order_id,
    customer_id,
    order_ts,
    status
FROM missing_in_target
UNION ALL
SELECT
    'unexpected in target',
    order_id,
    customer_id,
    order_ts,
    status
FROM unexpected_in_target
ORDER BY order_id, difference;
