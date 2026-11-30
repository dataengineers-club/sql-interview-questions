-- Events per day counted two ways: by UTC day and by the
-- New York business day.
-- event_time is stored in UTC without a zone. The first
-- AT TIME ZONE says "this is UTC"; the second converts it to
-- New York local time (DST aware).
WITH days AS (
    SELECT
        CAST(event_time AS DATE) AS utc_day,
        CAST(
            (event_time AT TIME ZONE 'UTC')
                AT TIME ZONE 'America/New_York'
            AS DATE
        ) AS local_day
    FROM app_events
),
by_utc AS (
    SELECT utc_day AS day, COUNT(*) AS events
    FROM days
    GROUP BY utc_day
),
by_local AS (
    SELECT local_day AS day, COUNT(*) AS events
    FROM days
    GROUP BY local_day
)
SELECT
    COALESCE(u.day, l.day) AS day,
    COALESCE(u.events, 0) AS events_utc_day,
    COALESCE(l.events, 0) AS events_new_york_day
FROM by_utc AS u
FULL OUTER JOIN by_local AS l
    ON l.day = u.day
ORDER BY day;
