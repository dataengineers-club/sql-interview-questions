"""Registry of the 45 exercises and how their output is checked."""

IDS = [f"Q{n:02d}" for n in range(1, 46)]

# Exercises where the row order is part of the answer (ranked lists, funnel steps).
# All other results are compared as sets of rows.
ORDERED = {"Q07", "Q13", "Q15", "Q18", "Q43"}

# Exercises that change data. The test runs the file on a fresh database and
# compares the resulting table instead of a query result.
MUTATING = {
    "Q25": "SELECT * FROM customer_import ORDER BY customer_id, updated_at, email, city",
    "Q36": "SELECT * FROM dim_customer ORDER BY customer_id",
    "Q39": "SELECT * FROM daily_revenue ORDER BY order_date",
}

# Extra queries that belong to an exercise and are printed in the book as well.
EXTRA = [("Q41", "counts"), ("Q41", "multiset"), ("Q42", "freshness"), ("Q42", "missing_days")]

# Files with DuckDB-only syntax have a portable twin that must give the same answer.
PORTABLE = ["Q15", "Q22", "Q24", "Q25"]

# Exercises that show a wrong query first.
WRONG = ["Q04", "Q09", "Q14", "Q19", "Q24"]


def expected_name(qid, variant=None):
    return qid.lower() if variant is None else f"{qid.lower()}_{variant}"
