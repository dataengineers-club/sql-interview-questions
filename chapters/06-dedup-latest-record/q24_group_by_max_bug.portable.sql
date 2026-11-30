-- Portable fix (runs as is in PostgreSQL): pick one whole
-- row per customer with ROW_NUMBER instead of taking MAX of
-- each column separately. SQL Server and MySQL have no
-- NULLS LAST; drop it there, because they already sort NULLs
-- last in a DESC sort.
SELECT
    customer_id,
    email,
    city,
    updated_at
FROM (
    SELECT
        customer_id,
        email,
        city,
        updated_at,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY updated_at DESC NULLS LAST, ingest_id DESC
        ) AS rn
    FROM customers_raw
    WHERE customer_id IS NOT NULL
) AS ranked
WHERE rn = 1
ORDER BY customer_id;
