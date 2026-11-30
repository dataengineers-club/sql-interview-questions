-- Three data tests written as queries that return the failing
-- rows.
-- An empty result means every test passed.
SELECT
    'customers.email not null' AS check_name,
    CAST(customer_id AS VARCHAR) AS row_key,
    email AS bad_value
FROM customers
WHERE email IS NULL

UNION ALL

SELECT
    'customers.email unique',
    CAST(customer_id AS VARCHAR),
    email
FROM customers
WHERE email IN (
    SELECT email
    FROM customers
    GROUP BY email
    HAVING COUNT(*) > 1
)

UNION ALL

-- exact match on purpose: 'Delivered' and 'shipped '
-- (trailing space) fail
SELECT
    'orders.status accepted values',
    CAST(order_id AS VARCHAR),
    status
FROM orders
-- NOT IN alone would let NULL slip through
WHERE status IS NULL
   OR status NOT IN (
       'pending', 'shipped', 'delivered', 'cancelled'
   )

ORDER BY check_name, row_key;
