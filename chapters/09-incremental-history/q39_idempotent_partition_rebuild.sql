-- Rebuild one day of daily_revenue. The run date is 2025-06-15.
-- Delete and insert run in one transaction, so readers never
-- see the day half done, and a rerun replaces the day again
-- instead of adding a second copy.
-- A day without orders ends up with no row, like every other
-- day without orders.
BEGIN TRANSACTION;

DELETE FROM daily_revenue
WHERE order_date = DATE '2025-06-15';

INSERT INTO daily_revenue (order_date, orders, revenue)
SELECT
    CAST(o.order_ts AS DATE) AS order_date,
    COUNT(DISTINCT o.order_id) AS orders,
    COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
FROM orders AS o
JOIN order_items AS oi
    ON oi.order_id = o.order_id
WHERE o.status <> 'cancelled'
  AND o.order_ts >= TIMESTAMP '2025-06-15 00:00:00'
  AND o.order_ts <  TIMESTAMP '2025-06-16 00:00:00'
GROUP BY CAST(o.order_ts AS DATE);

COMMIT;
