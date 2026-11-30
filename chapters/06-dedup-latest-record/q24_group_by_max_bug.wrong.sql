-- WRONG: every MAX() is computed on its own column.
-- For customer 2 this returns city 'Seattle' (the alphabetical
-- max) with the timestamp of the row that says 'Austin':
-- a row that never existed.
SELECT
    customer_id,
    MAX(email) AS email,
    MAX(city) AS city,
    MAX(updated_at) AS updated_at
FROM customers_raw
WHERE customer_id IS NOT NULL
GROUP BY customer_id
ORDER BY customer_id;
