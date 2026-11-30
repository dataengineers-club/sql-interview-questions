-- Revenue per product category.
-- Grain: one row per category that has at least one product.
-- Revenue = quantity * unit_price, counting every order that
-- was not cancelled.
WITH line_revenue AS (
    SELECT
        oi.product_id,
        -- NULL when the price is unknown
        oi.quantity * oi.unit_price AS revenue
    FROM order_items AS oi
    JOIN orders AS o
        ON o.order_id = oi.order_id
    WHERE o.status <> 'cancelled'
)
SELECT
    c.category_name,
    COALESCE(SUM(lr.revenue), 0) AS revenue
FROM categories AS c
JOIN products AS p
    ON p.category_id = c.category_id
-- LEFT JOIN keeps categories with no sales
LEFT JOIN line_revenue AS lr
    ON lr.product_id = p.product_id
GROUP BY c.category_id, c.category_name
ORDER BY revenue DESC, c.category_name;
