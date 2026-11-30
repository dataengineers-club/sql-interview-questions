-- Active subscribers on each day of March 2025.
-- Rule: active on day D when start_date <= D and
-- (end_date IS NULL or end_date > D).
-- end_date is exclusive: it is the first day without access.
-- A customer with two overlapping subscriptions is counted once.
WITH days AS (
    SELECT CAST(d AS DATE) AS day
    FROM generate_series(
        DATE '2025-03-01',
        DATE '2025-03-31',
        INTERVAL '1 day'
    ) AS t(d)
)
SELECT
    days.day,
    COUNT(DISTINCT s.customer_id) AS active_subscribers
FROM days
LEFT JOIN subscriptions AS s
    ON s.start_date <= days.day
   AND (s.end_date IS NULL OR s.end_date > days.day)
GROUP BY days.day
ORDER BY days.day;
