-- Signup to purchase funnel where the steps must happen in order.
-- Each step is the user's first such event at or after the
-- previous step, so a purchase made before signing up does not
-- count.
WITH signups AS (
    SELECT user_id, MIN(event_time) AS step_time
    FROM app_events
    WHERE event_type = 'signup'
    GROUP BY user_id
),
views AS (
    SELECT s.user_id, MIN(e.event_time) AS step_time
    FROM signups AS s
    JOIN app_events AS e
        ON e.user_id = s.user_id
       AND e.event_type = 'view_product'
       AND e.event_time >= s.step_time
    GROUP BY s.user_id
),
carts AS (
    SELECT v.user_id, MIN(e.event_time) AS step_time
    FROM views AS v
    JOIN app_events AS e
        ON e.user_id = v.user_id
       AND e.event_type = 'add_to_cart'
       AND e.event_time >= v.step_time
    GROUP BY v.user_id
),
purchases AS (
    SELECT c.user_id, MIN(e.event_time) AS step_time
    FROM carts AS c
    JOIN app_events AS e
        ON e.user_id = c.user_id
       AND e.event_type = 'purchase'
       AND e.event_time >= c.step_time
    GROUP BY c.user_id
),
step_counts AS (
    SELECT 1 AS step_no, 'signup' AS step, COUNT(*) AS users
    FROM signups
    UNION ALL
    SELECT 2, 'view_product', COUNT(*)
    FROM views
    UNION ALL
    SELECT 3, 'add_to_cart', COUNT(*)
    FROM carts
    UNION ALL
    SELECT 4, 'purchase', COUNT(*)
    FROM purchases
)
SELECT
    step_no,
    step,
    users,
    ROUND(
        100.0 * users
            / NULLIF(
                LAG(users) OVER (ORDER BY step_no), 0
            ),
        1
    ) AS pct_of_previous,
    ROUND(
        100.0 * users
            / NULLIF(
                FIRST_VALUE(users) OVER (ORDER BY step_no), 0
            ),
        1
    ) AS pct_of_signups
FROM step_counts
ORDER BY step_no;
