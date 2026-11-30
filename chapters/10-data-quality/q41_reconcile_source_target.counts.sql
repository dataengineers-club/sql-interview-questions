-- Companion check: row counts per day in source and target.
-- Only days where the counts differ are returned.
WITH source_daily AS (
    SELECT
        CAST(order_ts AS DATE) AS order_date,
        COUNT(*) AS row_count
    FROM orders
    GROUP BY CAST(order_ts AS DATE)
),
target_daily AS (
    SELECT
        CAST(order_ts AS DATE) AS order_date,
        COUNT(*) AS row_count
    FROM orders_dw
    GROUP BY CAST(order_ts AS DATE)
)
SELECT
    COALESCE(s.order_date, t.order_date) AS order_date,
    COALESCE(s.row_count, 0) AS source_rows,
    COALESCE(t.row_count, 0) AS target_rows
FROM source_daily AS s
FULL OUTER JOIN target_daily AS t
    ON t.order_date = s.order_date
WHERE COALESCE(s.row_count, 0) <> COALESCE(t.row_count, 0)
ORDER BY order_date;
