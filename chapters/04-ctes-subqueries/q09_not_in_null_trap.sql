-- Products that were never ordered.
-- NOT EXISTS ignores the NULL product_id rows instead of
-- failing on them.
SELECT
    p.product_id,
    p.product_name
FROM products AS p
WHERE NOT EXISTS (
    SELECT 1
    FROM order_items AS oi
    WHERE oi.product_id = p.product_id
)
ORDER BY p.product_id;
