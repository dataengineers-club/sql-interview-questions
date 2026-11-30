-- Select the next batch of changes to load, using the stored
-- high-water mark. The batch reaches back 1 day before the
-- watermark, so rows that arrived late (changed_at slightly
-- older than the watermark) are still picked up.
-- The batch is reduced to the latest change per customer,
-- which also removes rows that were delivered twice. Re-read
-- rows are only safe if the step that applies the batch skips
-- changes older than the last seq it already applied.
WITH settings AS (
    SELECT last_loaded_at - INTERVAL '1 day' AS read_from
    FROM etl_watermark
    WHERE table_name = 'customer_changes'
),
batch AS (
    SELECT c.*
    FROM customer_changes AS c
    CROSS JOIN settings AS s
    WHERE c.changed_at > s.read_from
),
latest AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY customer_id
            ORDER BY seq DESC
        ) AS rn
    FROM batch
)
SELECT
    seq,
    customer_id,
    op,
    email,
    city,
    changed_at
FROM latest
WHERE rn = 1
ORDER BY customer_id;
