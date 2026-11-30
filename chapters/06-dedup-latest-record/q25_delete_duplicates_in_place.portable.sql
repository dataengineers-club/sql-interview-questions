-- Version without a row id: rebuild the table from its
-- distinct rows inside one transaction (DuckDB, PostgreSQL).
-- In Snowflake or BigQuery use CREATE OR REPLACE TABLE t AS
-- SELECT DISTINCT * FROM t.
BEGIN TRANSACTION;

CREATE TEMPORARY TABLE customer_import_distinct AS
SELECT DISTINCT customer_id, email, city, updated_at
FROM customer_import;

DELETE FROM customer_import;

INSERT INTO customer_import (customer_id, email, city, updated_at)
SELECT customer_id, email, city, updated_at
FROM customer_import_distinct;

DROP TABLE customer_import_distinct;

COMMIT;
