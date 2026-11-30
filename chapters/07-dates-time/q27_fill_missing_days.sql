-- Orders per day for February 2025, with 0 on days without
-- orders.
-- generate_series includes both the start and the end date.
WITH spine AS (
    SELECT CAST(d AS DATE) AS order_date
    FROM generate_series(
        DATE '2025-02-01',
        DATE '2025-02-28',
        INTERVAL '1 day'
    ) AS t(d)
),
daily AS (
    SELECT
        CAST(order_ts AS DATE) AS order_date,
        COUNT(*) AS orders
    FROM orders
    WHERE status <> 'cancelled'
    GROUP BY CAST(order_ts AS DATE)
)
SELECT
    s.order_date,
    COALESCE(d.orders, 0) AS orders
FROM spine AS s
LEFT JOIN daily AS d
    ON d.order_date = s.order_date
ORDER BY s.order_date;
