# Uses the local virtual environment when it exists, otherwise python3 on PATH (CI).
PY := $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: setup data test cli-check cheatsheets

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.lock

data:
	$(PY) data/generate.py

test:
	$(PY) -m pytest

# Runs the README command line examples with the DuckDB CLI on a temporary database file:
# load the data, run a query, run a data-changing exercise, load again, check the table is back.
cli-check:
	@command -v duckdb >/dev/null || { echo "duckdb CLI not on PATH; skipping cli-check"; exit 0; }
	@tmp=$$(mktemp -d); db="$$tmp/practice.duckdb"; \
	duckdb --version && \
	duckdb "$$db" < data/load.sql > /dev/null && \
	duckdb "$$db" < chapters/03-joins-aggregations/q01_revenue_by_category.sql && \
	duckdb "$$db" < chapters/09-incremental-history/q36_merge_upsert.sql > /dev/null && \
	duckdb "$$db" < data/load.sql > /dev/null && \
	n=$$(duckdb -csv -noheader "$$db" -c "SELECT COUNT(*) FROM dim_customer") && \
	test "$$n" = 27 && echo "PASS cli-check (dim_customer back to $$n rows after reloading)"; \
	rc=$$?; rm -rf "$$tmp"; exit $$rc

cheatsheets:
	@echo "The cheat sheet PDFs will be added to cheatsheets/ with the first edition."
