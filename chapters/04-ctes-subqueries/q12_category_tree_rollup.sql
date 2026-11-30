-- Revenue rolled up to the top-level category.
-- The recursive CTE walks down from each root
-- (parent_id IS NULL).
-- Categories that cannot be reached from a root (missing
-- parent, or a cycle) are reported as 'Unassigned'.
WITH RECURSIVE tree AS (
    SELECT
        category_id,
        category_name AS top_category,
        1 AS depth
    FROM categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT
        c.category_id,
        t.top_category,
        t.depth + 1
    FROM categories AS c
    JOIN tree AS t
        ON c.parent_id = t.category_id
    WHERE t.depth < 10  -- safety stop in case the data ever loops
),
product_revenue AS (
    SELECT
        oi.product_id,
        SUM(oi.quantity * oi.unit_price) AS revenue
    FROM order_items AS oi
    JOIN orders AS o
        ON o.order_id = oi.order_id
    WHERE o.status <> 'cancelled'
    GROUP BY oi.product_id
)
SELECT
    COALESCE(t.top_category, 'Unassigned') AS top_category,
    SUM(pr.revenue) AS revenue
FROM product_revenue AS pr
JOIN products AS p
    ON p.product_id = pr.product_id
LEFT JOIN tree AS t
    ON t.category_id = p.category_id
GROUP BY COALESCE(t.top_category, 'Unassigned')
ORDER BY revenue DESC, top_category;
