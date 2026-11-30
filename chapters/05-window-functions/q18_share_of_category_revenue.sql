-- Each product's share of its category's revenue, in percent.
-- The window SUM gives the category total on every row;
-- no self-join needed.
WITH product_revenue AS (
    SELECT
        p.category_id,
        p.product_name,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM order_items AS oi
    JOIN orders AS o
        ON o.order_id = oi.order_id
    JOIN products AS p
        ON p.product_id = oi.product_id
    WHERE o.status <> 'cancelled'
    GROUP BY p.category_id, p.product_id, p.product_name
)
SELECT
    c.category_name,
    pr.product_name,
    pr.revenue,
    ROUND(
        100.0 * pr.revenue / NULLIF(
            SUM(pr.revenue) OVER (PARTITION BY pr.category_id),
            0
        ),
        1
    ) AS pct_of_category
FROM product_revenue AS pr
JOIN categories AS c
    ON c.category_id = pr.category_id
ORDER BY c.category_name, pr.revenue DESC, pr.product_name;
