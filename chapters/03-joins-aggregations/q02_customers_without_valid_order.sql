-- Customers without a valid order.
-- A customer whose only orders were cancelled counts as
-- "no valid order".
-- the customers table may hold the same row twice
SELECT DISTINCT
    c.customer_id,
    c.customer_name
FROM customers AS c
WHERE NOT EXISTS (
    SELECT 1
    FROM orders AS o
    WHERE o.customer_id = c.customer_id
      AND o.status <> 'cancelled'
)
ORDER BY c.customer_id;
