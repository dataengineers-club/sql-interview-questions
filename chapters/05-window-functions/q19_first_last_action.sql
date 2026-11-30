-- First and last action of every user.
-- The frame covers the whole partition, so LAST_VALUE sees
-- the last row.
-- event_id breaks ties between events with the same timestamp.
WITH framed AS (
    SELECT
        user_id,
        FIRST_VALUE(event_type) OVER (
            PARTITION BY user_id
            ORDER BY event_time, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND UNBOUNDED FOLLOWING
        ) AS first_event,
        LAST_VALUE(event_type) OVER (
            PARTITION BY user_id
            ORDER BY event_time, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND UNBOUNDED FOLLOWING
        ) AS last_event,
        MIN(event_time) OVER (PARTITION BY user_id) AS first_time,
        MAX(event_time) OVER (PARTITION BY user_id) AS last_time
    FROM app_events
)
SELECT DISTINCT
    user_id,
    first_event,
    first_time,
    last_event,
    last_time
FROM framed
ORDER BY user_id;
