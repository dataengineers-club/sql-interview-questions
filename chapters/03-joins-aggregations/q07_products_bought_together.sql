-- Pairs of products that appear together in at least 8 orders.
WITH order_products AS (  -- each product at most once per order
    SELECT DISTINCT
        oi.order_id,
        oi.product_id
    FROM order_items AS oi
    JOIN orders AS o
        ON o.order_id = oi.order_id
    WHERE o.status <> 'cancelled'
      AND oi.product_id IS NOT NULL
),
pairs AS (
    SELECT
        a.product_id AS product_a,
        b.product_id AS product_b,
        COUNT(*) AS orders_together
    FROM order_products AS a
    JOIN order_products AS b
        ON b.order_id = a.order_id
       -- each pair once, never a product with itself
       AND a.product_id < b.product_id
    GROUP BY a.product_id, b.product_id
    HAVING COUNT(*) >= 8
)
SELECT
    pa.product_name AS product_a,
    pb.product_name AS product_b,
    pairs.orders_together
FROM pairs
JOIN products AS pa
    ON pa.product_id = pairs.product_a
JOIN products AS pb
    ON pb.product_id = pairs.product_b
ORDER BY
    pairs.orders_together DESC,
    pa.product_name,
    pb.product_name;
