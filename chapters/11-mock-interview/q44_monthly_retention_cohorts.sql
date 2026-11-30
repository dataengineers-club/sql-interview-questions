-- Monthly retention: for each first-purchase cohort, the
-- percent of customers who bought again 1, 2 and 3 months
-- later. A customer who skips a month and comes back counts in
-- the month they return.
-- Months after the last month in the data are NULL (not
-- observed yet), not 0.
WITH customer_months AS (
    SELECT DISTINCT
        customer_id,
        CAST(date_trunc('month', order_ts) AS DATE)
            AS order_month
    FROM orders
    WHERE status <> 'cancelled'
),
cohorts AS (
    SELECT customer_id, MIN(order_month) AS cohort_month
    FROM customer_months
    GROUP BY customer_id
),
activity AS (
    SELECT
        c.cohort_month,
        m.customer_id,
        (
            EXTRACT(YEAR FROM m.order_month)
            - EXTRACT(YEAR FROM c.cohort_month)
        ) * 12
        + (
            EXTRACT(MONTH FROM m.order_month)
            - EXTRACT(MONTH FROM c.cohort_month)
        ) AS month_offset
    FROM customer_months AS m
    JOIN cohorts AS c
        ON c.customer_id = m.customer_id
),
pivoted AS (
    SELECT
        cohort_month,
        COUNT(CASE WHEN month_offset = 0 THEN 1 END)
            AS cohort_size,
        COUNT(CASE WHEN month_offset = 1 THEN 1 END) AS m1,
        COUNT(CASE WHEN month_offset = 2 THEN 1 END) AS m2,
        COUNT(CASE WHEN month_offset = 3 THEN 1 END) AS m3
    FROM activity
    GROUP BY cohort_month
),
last_month AS (
    SELECT MAX(order_month) AS max_month
    FROM customer_months
)
SELECT
    p.cohort_month,
    p.cohort_size,
    CASE
        WHEN p.cohort_month + INTERVAL '1 month' <= l.max_month
            THEN ROUND(100.0 * p.m1 / p.cohort_size, 1)
    END AS m1_pct,
    CASE
        WHEN p.cohort_month + INTERVAL '2 months' <= l.max_month
            THEN ROUND(100.0 * p.m2 / p.cohort_size, 1)
    END AS m2_pct,
    CASE
        WHEN p.cohort_month + INTERVAL '3 months' <= l.max_month
            THEN ROUND(100.0 * p.m3 / p.cohort_size, 1)
    END AS m3_pct
FROM pivoted AS p
CROSS JOIN last_month AS l
ORDER BY p.cohort_month;
