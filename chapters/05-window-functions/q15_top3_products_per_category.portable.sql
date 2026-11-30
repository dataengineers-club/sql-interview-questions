-- Same result without QUALIFY (PostgreSQL, MySQL 8, SQL Server):
-- rank in a subquery, then filter on the rank outside it.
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
),
ranked AS (
    SELECT
        c.category_name,
        pr.product_name,
        pr.revenue,
        RANK() OVER (
            PARTITION BY pr.category_id
            ORDER BY pr.revenue DESC
        ) AS revenue_rank
    FROM product_revenue AS pr
    JOIN categories AS c
        ON c.category_id = pr.category_id
)
SELECT category_name, product_name, revenue, revenue_rank
FROM ranked
WHERE revenue_rank <= 3
ORDER BY category_name, revenue_rank, product_name;
