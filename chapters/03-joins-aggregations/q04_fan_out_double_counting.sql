-- Item revenue and amount paid per month, without double
-- counting.
-- Each side is reduced to one row per order before the join.
WITH order_revenue AS (
    SELECT order_id, SUM(quantity * unit_price) AS item_revenue
    FROM order_items
    GROUP BY order_id
),
order_payments AS (
    SELECT order_id, SUM(amount) AS amount_paid
    FROM payments
    GROUP BY order_id
),
order_totals AS (  -- one row per order
    SELECT
        CAST(date_trunc('month', o.order_ts) AS DATE)
            AS order_month,
        COALESCE(r.item_revenue, 0) AS item_revenue,
        -- orders with no payment count as 0
        COALESCE(p.amount_paid, 0) AS amount_paid
    FROM orders AS o
    LEFT JOIN order_revenue AS r
        ON r.order_id = o.order_id
    LEFT JOIN order_payments AS p
        ON p.order_id = o.order_id
    WHERE o.status <> 'cancelled'
)
SELECT
    order_month,
    SUM(item_revenue) AS item_revenue,
    SUM(amount_paid) AS amount_paid
FROM order_totals
GROUP BY order_month
ORDER BY order_month;
