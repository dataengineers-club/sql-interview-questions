-- Orders per month with one column per status.
-- Status values are cleaned (trimmed, lower case) first;
-- anything that is still not a known status goes to "other".
WITH cleaned AS (
    SELECT
        CAST(date_trunc('month', order_ts) AS DATE)
            AS order_month,
        CASE
            WHEN LOWER(TRIM(status)) IN (
                'pending', 'shipped', 'delivered', 'cancelled'
            )
                THEN LOWER(TRIM(status))
            ELSE 'other'
        END AS status_group
    FROM orders
)
SELECT
    order_month,
    SUM(CASE WHEN status_group = 'pending' THEN 1 ELSE 0 END)
        AS pending,
    SUM(CASE WHEN status_group = 'shipped' THEN 1 ELSE 0 END)
        AS shipped,
    SUM(CASE WHEN status_group = 'delivered' THEN 1 ELSE 0 END)
        AS delivered,
    SUM(CASE WHEN status_group = 'cancelled' THEN 1 ELSE 0 END)
        AS cancelled,
    SUM(CASE WHEN status_group = 'other' THEN 1 ELSE 0 END)
        AS other,
    COUNT(*) AS total
FROM cleaned
GROUP BY order_month
ORDER BY order_month;
