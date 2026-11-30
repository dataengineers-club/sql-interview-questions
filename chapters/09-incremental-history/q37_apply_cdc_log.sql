-- Current state of every customer after applying the whole
-- change log. seq is the order of the source log, so it
-- decides which change is last, even when rows arrive out of
-- order or changed_at clocks disagree.
-- A customer whose last change is a delete is not in the
-- current state.
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY seq DESC
        ) AS rn
    FROM customer_changes
)
SELECT
    customer_id,
    email,
    city,
    seq AS last_seq
FROM ranked
WHERE rn = 1
  AND op <> 'D'
ORDER BY customer_id;
