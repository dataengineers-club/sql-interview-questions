-- Rank products inside each category by units sold,
-- showing ROW_NUMBER, RANK and DENSE_RANK side by side.
WITH units AS (  -- one row per product that sold at least once
    SELECT
        p.category_id,
        p.product_id,
        p.product_name,
        SUM(oi.quantity) AS units_sold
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
    u.product_name,
    u.units_sold,
    ROW_NUMBER() OVER (
        PARTITION BY u.category_id
        ORDER BY u.units_sold DESC, u.product_name, u.product_id
    ) AS row_num,
    RANK() OVER (
        PARTITION BY u.category_id
        ORDER BY u.units_sold DESC
    ) AS rank_num,
    DENSE_RANK() OVER (
        PARTITION BY u.category_id
        ORDER BY u.units_sold DESC
    ) AS dense_rank_num
FROM units AS u
JOIN categories AS c
    ON c.category_id = u.category_id
ORDER BY c.category_name, row_num;
