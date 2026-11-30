-- Freshness check: the data is stale when the newest event is
-- more than 6 hours older than the time of the check. An empty
-- table is stale too.
SELECT
    MAX(event_time) AS newest_event,
    TIMESTAMP '2025-04-01 06:00:00' AS checked_at,
    CASE
        WHEN MAX(event_time) IS NULL THEN 'stale (no rows)'
        WHEN MAX(event_time)
            < TIMESTAMP '2025-04-01 06:00:00' - INTERVAL '6 hours'
            THEN 'stale'
        ELSE 'fresh'
    END AS freshness
FROM app_events;
