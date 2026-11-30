-- Volume check: compare each day's event count with the
-- average of the 7 days before it.
-- Flag days below 50% or above 150% of that average.
-- Days with fewer than 7 earlier days of history are not judged.
WITH daily AS (
    SELECT
        CAST(event_time AS DATE) AS event_date,
        COUNT(*) AS events
    FROM app_events
    GROUP BY CAST(event_time AS DATE)
),
with_history AS (
    SELECT
        event_date,
        events,
        AVG(events) OVER (
            ORDER BY event_date
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) AS trailing_avg,
        COUNT(*) OVER (
            ORDER BY event_date
            ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING
        ) AS history_days
    FROM daily
)
SELECT
    event_date,
    events,
    ROUND(trailing_avg, 1) AS trailing_avg_7d,
    CASE
        WHEN history_days < 7 THEN 'not enough history'
        WHEN events < 0.5 * trailing_avg THEN 'too low'
        WHEN events > 1.5 * trailing_avg THEN 'too high'
        ELSE 'ok'
    END AS volume_check
FROM with_history
ORDER BY event_date;
