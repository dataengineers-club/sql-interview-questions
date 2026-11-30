-- 7-day moving average of daily revenue for February 2025.
-- A date spine turns days without orders into 0 instead of
-- skipping them.
-- The average is shown only when the window holds a full 7 days.
WITH daily AS (
    SELECT
        CAST(o.order_ts AS DATE) AS order_date,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders AS o
    JOIN order_items AS oi
        ON oi.order_id = o.order_id
    WHERE o.status <> 'cancelled'
    GROUP BY CAST(o.order_ts AS DATE)
),
-- starts 6 days early so February 1 has a full window
spine AS (
    SELECT CAST(d AS DATE) AS day
    FROM generate_series(
        DATE '2025-01-26',
        DATE '2025-02-28',
        INTERVAL '1 day'
    ) AS t(d)
),
filled AS (
    SELECT
        s.day,
        COALESCE(d.revenue, 0) AS revenue
    FROM spine AS s
    LEFT JOIN daily AS d
        ON d.order_date = s.day
),
moving AS (
    SELECT
        day,
        revenue,
        AVG(revenue) OVER (
            ORDER BY day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS avg_7d,
        COUNT(*) OVER (
            ORDER BY day
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS days_in_window
    FROM filled
)
SELECT
    day,
    revenue,
    CASE
        WHEN days_in_window = 7 THEN ROUND(avg_7d, 2)
    END AS moving_avg_7d
FROM moving
WHERE day >= DATE '2025-02-01'
ORDER BY day;
