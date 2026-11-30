-- Latest row per customer, taken as a whole row.
-- arg_max(value, key) returns the value from the row with the
-- highest key. The key is a struct, compared field by field:
-- rows with a timestamp first, then the newest timestamp, then
-- the latest load (ingest_id) to break ties.
WITH latest AS (
    SELECT
        customer_id,
        arg_max(
            {
                'email': email,
                'city': city,
                'updated_at': updated_at
            },
            {
                'has_time': updated_at IS NOT NULL,
                'updated_at': COALESCE(
                    updated_at, TIMESTAMP '1900-01-01 00:00:00'
                ),
                'ingest_id': ingest_id
            }
        ) AS latest_row
    FROM customers_raw
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    customer_id,
    latest_row.email,
    latest_row.city,
    latest_row.updated_at
FROM latest
ORDER BY customer_id;
