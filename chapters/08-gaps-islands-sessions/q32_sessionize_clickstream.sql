-- Assign a session number to every event.
-- A new session starts when more than 30 minutes passed since
-- the user's previous event. A gap of exactly 30:00 stays in
-- the same session.
WITH with_previous AS (
    SELECT
        event_id,
        user_id,
        event_time,
        LAG(event_time) OVER (
            PARTITION BY user_id
            ORDER BY event_time, event_id
        ) AS prev_time
    FROM app_events
),
flagged AS (
    SELECT
        *,
        CASE
            WHEN prev_time IS NULL THEN 1
            WHEN event_time - prev_time > INTERVAL '30 minutes'
                THEN 1
            ELSE 0
        END AS new_session
    FROM with_previous
)
SELECT
    user_id,
    event_id,
    event_time,
    SUM(new_session) OVER (
        PARTITION BY user_id
        ORDER BY event_time, event_id
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS session_no
FROM flagged
ORDER BY user_id, event_time, event_id;
