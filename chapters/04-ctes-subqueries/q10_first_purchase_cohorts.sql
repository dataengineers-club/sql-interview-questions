-- How many customers made their first purchase in each month.
-- Cancelled orders are not purchases, so they never start
-- a cohort.
-- Months are calendar months of the stored timestamp (UTC).
WITH first_orders AS (  -- one row per customer
    SELECT
        customer_id,
        MIN(order_ts) AS first_order_ts
    FROM orders
    WHERE status <> 'cancelled'
    GROUP BY customer_id
),
cohorts AS (
    SELECT
        customer_id,
        CAST(date_trunc('month', first_order_ts) AS DATE)
            AS cohort_month
    FROM first_orders
)
SELECT
    cohort_month,
    COUNT(*) AS customers
FROM cohorts
GROUP BY cohort_month
ORDER BY cohort_month;
