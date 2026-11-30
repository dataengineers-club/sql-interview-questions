-- Upsert the latest raw row of every customer into dim_customer.
-- The source is reduced to one row per key first: MERGE needs
-- unique source keys. Rows are only updated when a tracked
-- value really changed (NULL-safe compare), so running the
-- statement twice changes nothing the second time.
MERGE INTO dim_customer AS t
USING (
    SELECT customer_id, email, city, updated_at
    FROM (
        SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY customer_id
                ORDER BY
                    updated_at DESC NULLS LAST,
                    ingest_id DESC
            ) AS rn
        FROM customers_raw
        WHERE customer_id IS NOT NULL
    ) AS ranked
    WHERE rn = 1
) AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND (t.email IS DISTINCT FROM s.email
               OR t.city IS DISTINCT FROM s.city) THEN
    UPDATE SET
        email = s.email,
        city = s.city,
        updated_at = s.updated_at
WHEN NOT MATCHED THEN
    INSERT (customer_id, email, city, updated_at)
    VALUES (s.customer_id, s.email, s.city, s.updated_at);
