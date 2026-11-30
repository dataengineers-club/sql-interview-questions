-- Rows that appear more than once in customers_raw.
-- ingest_id is assigned by the loader on every load, so it is
-- left out: two rows are duplicates when all business columns
-- match. GROUP BY puts NULLs in the same group, so rows that
-- are both NULL in a column still match.
SELECT
    customer_id,
    email,
    city,
    updated_at,
    COUNT(*) AS copies
FROM customers_raw
GROUP BY customer_id, email, city, updated_at
HAVING COUNT(*) > 1
ORDER BY customer_id, updated_at;
