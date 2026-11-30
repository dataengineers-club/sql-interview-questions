-- Order lines whose product does not exist in the products table.
-- A NULL product_id and an id that points nowhere are
-- different problems, so the query labels them separately.
SELECT
    CASE
        WHEN oi.product_id IS NULL THEN 'missing product_id'
        ELSE 'unknown product_id'
    END AS problem,
    oi.order_id,
    oi.line_no,
    oi.product_id
FROM order_items AS oi
LEFT JOIN products AS p
    ON p.product_id = oi.product_id
WHERE p.product_id IS NULL
ORDER BY problem, oi.order_id, oi.line_no;
