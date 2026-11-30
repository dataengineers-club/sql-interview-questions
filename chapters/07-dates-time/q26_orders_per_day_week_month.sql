-- Orders per day, per week and per month around the turn of
-- the year. The window is half-open: from 2025-12-22 00:00 up
-- to, but not including, 2026-01-05 00:00.
-- date_trunc('week', ...) starts weeks on Monday (ISO); the
-- Sunday version subtracts the day of the week (Sunday = 0)
-- from the date.
WITH window_orders AS (
    SELECT order_ts
    FROM orders
    WHERE order_ts >= TIMESTAMP '2025-12-22 00:00:00'
      AND order_ts <  TIMESTAMP '2026-01-05 00:00:00'
)
SELECT
    'day' AS grain,
    CAST(order_ts AS DATE) AS period_start,
    COUNT(*) AS orders
FROM window_orders
GROUP BY CAST(order_ts AS DATE)
UNION ALL
SELECT
    'week (Monday)',
    CAST(date_trunc('week', order_ts) AS DATE),
    COUNT(*)
FROM window_orders
GROUP BY CAST(date_trunc('week', order_ts) AS DATE)
UNION ALL
SELECT
    'week (Sunday)',
    CAST(order_ts AS DATE)
        - CAST(EXTRACT(DOW FROM order_ts) AS INTEGER),
    COUNT(*)
FROM window_orders
GROUP BY
    CAST(order_ts AS DATE)
        - CAST(EXTRACT(DOW FROM order_ts) AS INTEGER)
UNION ALL
SELECT
    'month',
    CAST(date_trunc('month', order_ts) AS DATE),
    COUNT(*)
FROM window_orders
GROUP BY CAST(date_trunc('month', order_ts) AS DATE)
ORDER BY grain, period_start;
