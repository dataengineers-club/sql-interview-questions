-- WRONG: order_items.product_id contains a NULL, so
-- "product_id NOT IN (...)" is never TRUE for any product
-- and the query returns no rows at all.
SELECT
    p.product_id,
    p.product_name
FROM products AS p
WHERE p.product_id NOT IN (
    SELECT oi.product_id
    FROM order_items AS oi
)
ORDER BY p.product_id;
