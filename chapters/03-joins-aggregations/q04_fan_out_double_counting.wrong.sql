-- WRONG: items and payments are joined at different grains.
-- An order with 3 items and 2 payments produces 6 rows,
-- so both sums are counted more than once.
SELECT
    CAST(date_trunc('month', o.order_ts) AS DATE) AS order_month,
    SUM(oi.quantity * oi.unit_price) AS item_revenue,
    SUM(pay.amount) AS amount_paid
FROM orders AS o
JOIN order_items AS oi
    ON oi.order_id = o.order_id
LEFT JOIN payments AS pay
    ON pay.order_id = o.order_id
WHERE o.status <> 'cancelled'
GROUP BY CAST(date_trunc('month', o.order_ts) AS DATE)
ORDER BY order_month;
