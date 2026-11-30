-- Daily session metrics: number of sessions, average duration,
-- average depth (events per session) and bounce rate (sessions
-- with a single event).
-- A session belongs to the day it started, even if it runs past
-- midnight.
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
),
sessionized AS (
    SELECT
        user_id,
        event_time,
        SUM(new_session) OVER (
            PARTITION BY user_id
            ORDER BY event_time, event_id
            ROWS BETWEEN UNBOUNDED PRECEDING
                     AND CURRENT ROW
        ) AS session_no
    FROM flagged
),
sessions AS (  -- one row per session
    SELECT
        user_id,
        session_no,
        MIN(event_time) AS session_start,
        MAX(event_time) AS session_end,
        COUNT(*) AS events
    FROM sessionized
    GROUP BY user_id, session_no
)
SELECT
    CAST(session_start AS DATE) AS session_date,
    COUNT(*) AS sessions,
    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (session_end - session_start))
                / 60.0
        ),
        1
    ) AS avg_minutes,
    ROUND(AVG(events), 1) AS avg_events,
    ROUND(
        100.0 * SUM(CASE WHEN events = 1 THEN 1 ELSE 0 END)
            / COUNT(*),
        1
    ) AS bounce_rate_pct
FROM sessions
GROUP BY CAST(session_start AS DATE)
ORDER BY session_date;
