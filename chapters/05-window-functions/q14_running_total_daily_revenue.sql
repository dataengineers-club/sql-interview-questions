-- Running total of daily revenue for March 2025.
-- Step 1 aggregates to one row per day; step 2 adds the window.
WITH daily AS (
    SELECT
        CAST(o.order_ts AS DATE) AS order_date,
        -- unknown prices count as 0
        COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue
    FROM orders AS o
    JOIN order_items AS oi
        ON oi.order_id = o.order_id
    WHERE o.status <> 'cancelled'
      AND o.order_ts >= TIMESTAMP '2025-03-01 00:00:00'
      AND o.order_ts <  TIMESTAMP '2025-04-01 00:00:00'
    GROUP BY CAST(o.order_ts AS DATE)
)
SELECT
    order_date,
    revenue,
    SUM(revenue) OVER (
        ORDER BY order_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_total
FROM daily
ORDER BY order_date;
