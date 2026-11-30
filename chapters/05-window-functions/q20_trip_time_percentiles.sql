-- Median and 90th percentile trip time (minutes) per city.
-- Only completed trips with both timestamps count;
-- PERCENTILE_CONT interpolates, so an even number of trips
-- gives the average of the two middle values.
WITH durations AS (
    SELECT
        city,
        EXTRACT(EPOCH FROM (dropoff_at - pickup_at)) / 60.0
            AS minutes
    FROM trips
    WHERE status = 'completed'
      AND pickup_at IS NOT NULL
      AND dropoff_at IS NOT NULL
)
SELECT
    city,
    COUNT(*) AS trips,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY minutes), 1
    ) AS median_minutes,
    ROUND(
        PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY minutes), 1
    ) AS p90_minutes
FROM durations
GROUP BY city
ORDER BY city;
