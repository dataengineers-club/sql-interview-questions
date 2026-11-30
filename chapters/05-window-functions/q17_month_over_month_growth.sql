-- Month-over-month revenue growth in percent.
-- A month spine makes sure LAG always looks at the calendar
-- month before, even if a month had no sales.
WITH monthly AS (
    SELECT
        CAST(date_trunc('month', o.order_ts) AS DATE)
            AS sales_month,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM orders AS o
    JOIN order_items AS oi
        ON oi.order_id = o.order_id
    WHERE o.status <> 'cancelled'
    GROUP BY CAST(date_trunc('month', o.order_ts) AS DATE)
),
months AS (
    SELECT CAST(m AS DATE) AS sales_month
    FROM generate_series(
        (SELECT MIN(sales_month) FROM monthly),
        (SELECT MAX(sales_month) FROM monthly),
        INTERVAL '1 month'
    ) AS t(m)
),
filled AS (
    SELECT
        months.sales_month,
        COALESCE(monthly.revenue, 0) AS revenue
    FROM months
    LEFT JOIN monthly
        ON monthly.sales_month = months.sales_month
),
with_previous AS (
    SELECT
        sales_month,
        revenue,
        LAG(revenue) OVER (ORDER BY sales_month) AS prev_revenue
    FROM filled
)
SELECT
    sales_month,
    revenue,
    prev_revenue,
    -- NULL for the first month and after a zero-revenue month
    ROUND(
        100.0 * (revenue - prev_revenue)
            / NULLIF(prev_revenue, 0),
        1
    ) AS growth_pct
FROM with_previous
ORDER BY sales_month;
