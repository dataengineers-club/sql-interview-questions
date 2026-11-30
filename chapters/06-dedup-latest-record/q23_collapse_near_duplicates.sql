-- Remove events that repeat the same user and event type
-- within 5 seconds. Each event is compared with the previous
-- event of the same type (kept or not), so a chain of events
-- 3 seconds apart collapses into its first event.
-- A gap of exactly 5 seconds still counts as a duplicate.
WITH with_previous AS (
    SELECT
        event_id,
        user_id,
        event_type,
        event_time,
        LAG(event_time) OVER (
            PARTITION BY user_id, event_type
            ORDER BY event_time, event_id
        ) AS prev_time
    FROM app_events
),
flagged AS (
    SELECT
        *,
        CASE
            WHEN prev_time IS NOT NULL
             AND event_time - prev_time <= INTERVAL '5 seconds'
                THEN 1
            ELSE 0
        END AS is_duplicate
    FROM with_previous
)
SELECT
    event_id,
    user_id,
    event_type,
    event_time
FROM flagged
WHERE is_duplicate = 0
ORDER BY event_id;
