# Chapter 6 rules

- Q21: duplicates compare the business columns (customer_id, email, city, updated_at); ingest_id is assigned per load and is ignored; NULLs in the same column count as equal (GROUP BY semantics).
- Q22: latest = highest updated_at, NULL timestamps last, ties broken by the highest ingest_id; rows without a customer_id are dropped.
- Q23: an event is a duplicate when the previous event of the same user and type (kept or not) is at most 5 seconds earlier (exactly 5 s counts as a duplicate); a chain of events each within 5 seconds therefore collapses into its first event.
- Q24: same rule as Q22; the DuckDB fix uses arg_max with a struct key (has timestamp, timestamp, ingest_id); the portable fix uses ROW_NUMBER.
- Q25: duplicates are rows equal in every column of customer_import (a table with no key); one copy is kept (the lowest rowid); rerunning deletes nothing.
