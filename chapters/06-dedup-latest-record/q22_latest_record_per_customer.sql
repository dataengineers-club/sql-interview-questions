-- Keep the newest row per customer.
-- Ties on updated_at are broken by load order (ingest_id),
-- and rows without a timestamp sort last, so they only win
-- when alone.
SELECT
    customer_id,
    email,
    city,
    updated_at
FROM customers_raw
-- a row without a key cannot belong to anyone
WHERE customer_id IS NOT NULL
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY customer_id
    ORDER BY updated_at DESC NULLS LAST, ingest_id DESC
) = 1
ORDER BY customer_id;
