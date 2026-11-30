-- Longest login streak for every user, including users who
-- never logged in (0).
-- When two streaks tie for longest, the earlier one is reported.
WITH login_days AS (
    SELECT DISTINCT
        user_id,
        CAST(login_ts AS DATE) AS login_date
    FROM logins
),
islands AS (
    SELECT
        user_id,
        login_date,
        login_date - CAST(
            ROW_NUMBER() OVER (
                PARTITION BY user_id
                ORDER BY login_date
            ) AS INTEGER
        ) AS island_key
    FROM login_days
),
streaks AS (
    SELECT
        user_id,
        MIN(login_date) AS streak_start,
        COUNT(*) AS days
    FROM islands
    GROUP BY user_id, island_key
),
ranked AS (
    SELECT
        user_id,
        streak_start,
        days,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY days DESC, streak_start
        ) AS rn
    FROM streaks
)
SELECT
    u.user_id,
    COALESCE(r.days, 0) AS longest_streak,
    r.streak_start
FROM users AS u
LEFT JOIN ranked AS r
    ON r.user_id = u.user_id
   AND r.rn = 1
ORDER BY u.user_id;
