-- Monthly active buyers and the share of them who ordered
-- 2 or more times that month.
WITH buyer_months AS (  -- one row per customer per month
    SELECT
        CAST(date_trunc('month', order_ts) AS DATE)
            AS order_month,
        customer_id,
        COUNT(*) AS orders
    FROM orders
    WHERE status <> 'cancelled'
    GROUP BY
        CAST(date_trunc('month', order_ts) AS DATE),
        customer_id
),
monthly AS (
    SELECT
        order_month,
        COUNT(*) AS active_buyers,
        SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END)
            AS repeat_buyers
    FROM buyer_months
    GROUP BY order_month
)
SELECT
    order_month,
    active_buyers,
    repeat_buyers,
    -- multiply by 1.0 first so no engine does integer division
    ROUND(1.0 * repeat_buyers / NULLIF(active_buyers, 0), 3)
        AS repeat_rate
FROM monthly
ORDER BY order_month;
