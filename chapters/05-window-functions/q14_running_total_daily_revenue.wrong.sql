-- WRONG: the window runs over order lines, not days.
-- Each day appears once per line, and because the default
-- frame is RANGE, every line of a day shows the same total,
-- already including later lines.
SELECT
    CAST(o.order_ts AS DATE) AS order_date,
    SUM(oi.quantity * oi.unit_price) OVER (
        ORDER BY CAST(o.order_ts AS DATE)
    ) AS running_total
FROM orders AS o
JOIN order_items AS oi
    ON oi.order_id = o.order_id
WHERE o.status <> 'cancelled'
  AND o.order_ts >= TIMESTAMP '2025-03-01 00:00:00'
  AND o.order_ts <  TIMESTAMP '2025-04-01 00:00:00'
ORDER BY order_date;
