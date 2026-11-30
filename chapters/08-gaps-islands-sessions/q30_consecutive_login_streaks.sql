-- Streaks of consecutive login days per user.
-- Trick: within a streak, login_date minus its row number is
-- the same date.
-- one row per user per day (UTC), however many logins
WITH login_days AS (
    SELECT DISTINCT
        user_id,
        CAST(login_ts AS DATE) AS login_date
    FROM logins
),
numbered AS (
    SELECT
        user_id,
        login_date,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY login_date
        ) AS rn
    FROM login_days
),
islands AS (
    SELECT
        user_id,
        login_date,
        login_date - CAST(rn AS INTEGER) AS island_key
    FROM numbered
)
SELECT
    user_id,
    MIN(login_date) AS streak_start,
    MAX(login_date) AS streak_end,
    COUNT(*) AS days
FROM islands
GROUP BY user_id, island_key
ORDER BY user_id, streak_start;
