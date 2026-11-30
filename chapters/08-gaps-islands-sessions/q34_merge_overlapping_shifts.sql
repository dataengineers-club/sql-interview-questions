-- Merge overlapping shifts into continuous blocks per driver.
-- A shift starts a new block only when it starts after every
-- earlier shift has ended. Touching shifts (one ends exactly
-- when the next starts) are merged.
WITH ordered AS (
    SELECT
        driver_id,
        shift_id,
        shift_start,
        shift_end,
        MAX(shift_end) OVER (
            PARTITION BY driver_id
            ORDER BY shift_start, shift_end, shift_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS latest_end_so_far
    FROM shifts
),
flagged AS (
    SELECT
        *,
        CASE
            WHEN latest_end_so_far IS NULL THEN 1
            WHEN shift_start > latest_end_so_far THEN 1
            ELSE 0
        END AS new_block
    FROM ordered
),
grouped AS (
    SELECT
        *,
        SUM(new_block) OVER (
            PARTITION BY driver_id
            ORDER BY shift_start, shift_end, shift_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS block_no
    FROM flagged
)
SELECT
    driver_id,
    MIN(shift_start) AS block_start,
    MAX(shift_end) AS block_end,
    COUNT(*) AS shifts
FROM grouped
GROUP BY driver_id, block_no
ORDER BY driver_id, block_start;
