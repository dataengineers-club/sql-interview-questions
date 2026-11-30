-- SCD Type 2 history from daily snapshots.
-- A new version starts on a customer's first snapshot and
-- whenever email or city differs from the previous snapshot
-- (IS DISTINCT FROM treats NULLs as values).
-- valid_to is exclusive: it is the valid_from of the next
-- version.
WITH compared AS (
    SELECT
        snapshot_date,
        customer_id,
        email,
        city,
        LAG(snapshot_date) OVER (
            PARTITION BY customer_id
            ORDER BY snapshot_date
        ) AS prev_date,
        LAG(email) OVER (
            PARTITION BY customer_id
            ORDER BY snapshot_date
        ) AS prev_email,
        LAG(city) OVER (
            PARTITION BY customer_id
            ORDER BY snapshot_date
        ) AS prev_city
    FROM customer_snapshots
),
version_starts AS (
    SELECT
        customer_id,
        email,
        city,
        snapshot_date AS valid_from
    FROM compared
    WHERE prev_date IS NULL
       OR email IS DISTINCT FROM prev_email
       OR city IS DISTINCT FROM prev_city
)
SELECT
    customer_id,
    email,
    city,
    valid_from,
    LEAD(valid_from) OVER (
        PARTITION BY customer_id
        ORDER BY valid_from
    ) AS valid_to,
    CASE
        WHEN LEAD(valid_from) OVER (
            PARTITION BY customer_id
            ORDER BY valid_from
        ) IS NULL
            THEN TRUE
        ELSE FALSE
    END AS is_current
FROM version_starts
ORDER BY customer_id, valid_from;
