-- Companion check: calendar days with no events at all.
-- The volume check only sees days that have rows, so a day
-- with 0 events is never judged. A date spine from the first
-- to the last event day finds those days.
WITH calendar AS (
    SELECT CAST(d AS DATE) AS event_date
    FROM generate_series(
        (SELECT CAST(MIN(event_time) AS DATE) FROM app_events),
        (SELECT CAST(MAX(event_time) AS DATE) FROM app_events),
        INTERVAL '1 day'
    ) AS t(d)
),
daily AS (
    SELECT
        CAST(event_time AS DATE) AS event_date,
        COUNT(*) AS events
    FROM app_events
    GROUP BY CAST(event_time AS DATE)
)
SELECT
    c.event_date,
    COALESCE(d.events, 0) AS events,
    'missing day' AS volume_check
FROM calendar AS c
LEFT JOIN daily AS d
    ON d.event_date = c.event_date
WHERE d.events IS NULL
ORDER BY c.event_date;
