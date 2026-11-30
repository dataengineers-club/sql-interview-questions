-- Orders worth more than the same customer's average order.
WITH order_amounts AS (  -- one row per order
    SELECT
        o.order_id,
        o.customer_id,
        SUM(oi.quantity * oi.unit_price) AS amount
    FROM orders AS o
    JOIN order_items AS oi
        ON oi.order_id = o.order_id
    WHERE o.status <> 'cancelled'
    GROUP BY o.order_id, o.customer_id
),
customer_averages AS (  -- one row per customer
    SELECT
        customer_id,
        -- AVG skips orders whose amount is NULL
        AVG(amount) AS avg_amount
    FROM order_amounts
    GROUP BY customer_id
)
SELECT
    oa.order_id,
    oa.customer_id,
    oa.amount,
    ROUND(ca.avg_amount, 2) AS customer_avg
FROM order_amounts AS oa
JOIN customer_averages AS ca
    ON ca.customer_id = oa.customer_id
-- strictly above, so a one-order customer never qualifies
WHERE oa.amount > ca.avg_amount
ORDER BY oa.customer_id, oa.order_id;
