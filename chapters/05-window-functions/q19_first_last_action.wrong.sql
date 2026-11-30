-- WRONG: with ORDER BY and no frame clause, the window frame
-- stops at the current row, so LAST_VALUE returns the current
-- row's event.
-- DISTINCT then keeps one row per different "last" value.
SELECT DISTINCT
    user_id,
    FIRST_VALUE(event_type) OVER (
        PARTITION BY user_id
        ORDER BY event_time, event_id
    ) AS first_event,
    LAST_VALUE(event_type) OVER (
        PARTITION BY user_id
        ORDER BY event_time, event_id
    ) AS last_event
FROM app_events
ORDER BY user_id, first_event, last_event;
