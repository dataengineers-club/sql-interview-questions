-- Daily revenue in March 2025 next to the same weekday one
-- week earlier.
WITH daily AS (  -- one row per day that had orders
    SELECT
        CAST(o.order_ts AS DATE) AS order_date,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders AS o
    JOIN order_items AS oi
        ON oi.order_id = o.order_id
    WHERE o.status <> 'cancelled'
    GROUP BY CAST(o.order_ts AS DATE)
)
SELECT
    d.order_date,
    d.revenue,
    -- NULL when that day had no orders
    lw.revenue AS revenue_last_week,
    d.revenue - lw.revenue AS change
FROM daily AS d
LEFT JOIN daily AS lw
    ON lw.order_date = d.order_date - INTERVAL '7 days'
-- filter after the join
WHERE d.order_date BETWEEN DATE '2025-03-01'
                      AND DATE '2025-03-31'
ORDER BY d.order_date;
