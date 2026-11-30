-- Delete exact duplicate rows from customer_import, keeping
-- one copy of each. The table has no key, so DuckDB's hidden
-- rowid column tells the copies apart.
-- Running it a second time deletes nothing.
DELETE FROM customer_import
WHERE rowid IN (
    SELECT rowid
    FROM (
        SELECT
            rowid,
            ROW_NUMBER() OVER (
                PARTITION BY customer_id, email, city, updated_at
                ORDER BY rowid
            ) AS copy_no
        FROM customer_import
    ) AS numbered
    WHERE copy_no > 1
);
