#!/usr/bin/env python3
"""Run the book's 'runs unchanged' queries on PostgreSQL and MySQL 8.

This is a standalone evidence runner, not part of the default pytest suite
(those engines are not required to use the companion repo). Re-run from the
repository root:

    companion/.venv/bin/python tests/cross_engine.py

It writes reviews/evidence/cross-engine-YYYY-MM-DD.md (or --out) and exits
nonzero if any executed query disagrees with the DuckDB expected output.
"""
from __future__ import annotations

import argparse, csv, datetime, os, re, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

COMP = Path(__file__).resolve().parents[1]
BOOK = COMP.parent
DATA = COMP / "data"
EXPECTED = COMP / "tests" / "expected"
DATE = datetime.date.today().isoformat()

TABLES = [
    "categories", "products", "customers", "orders", "order_items", "payments",
    "orders_dw", "daily_revenue", "users", "app_events", "logins",
    "customers_raw", "customer_import", "customer_changes", "etl_watermark",
    "customer_snapshots", "dim_customer", "plans", "subscriptions", "invoices",
    "drivers", "trips", "shifts",
]

# All CREATE OR REPLACE TABLE blocks from data/schema.sql, rewritten to
# portable CREATE TABLE. VARCHAR becomes TEXT so MySQL does not need a length.
def portable_ddl() -> str:
    text = (DATA / "schema.sql").read_text()
    text = text.replace("CREATE OR REPLACE TABLE", "CREATE TABLE")
    text = re.sub(r"\bVARCHAR\b", "TEXT", text)
    drops = "\n".join(f"DROP TABLE IF EXISTS {t};" for t in reversed(TABLES))
    return drops + "\n" + text


def read_sql(rel: str) -> str:
    p = COMP / rel
    # strip leading comment-only lines? Keep the whole file; engines accept -- comments.
    return p.read_text()


# Queries the book claims run unchanged on every listed engine.
CASES = [
    dict(id="Q01", title="Revenue by product category",
         file="chapters/03-joins-aggregations/q01_revenue_by_category.sql",
         expected="q01.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q02", title="Customers without a valid order (NOT EXISTS)",
         file="chapters/03-joins-aggregations/q02_customers_without_valid_order.sql",
         expected="q02.csv",
         claim="The NOT EXISTS and LEFT JOIN versions run unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q02-left", title="Customers without a valid order (LEFT JOIN)",
         sql="""SELECT DISTINCT c.customer_id, c.customer_name
FROM customers AS c
LEFT JOIN orders AS o
    ON o.customer_id = c.customer_id
   AND o.status <> 'cancelled'
WHERE o.order_id IS NULL
ORDER BY c.customer_id;""",
         expected="q02.csv",
         claim="(same as Q02 LEFT JOIN version)"),
    dict(id="Q02-except", title="Customers without a valid order (EXCEPT, ids only)",
         sql="""SELECT customer_id FROM customers
EXCEPT
SELECT customer_id FROM orders WHERE status <> 'cancelled'
ORDER BY customer_id;""",
         expected_ids="q02.csv",
         claim="EXCEPT works in PostgreSQL ... and MySQL 8.0.31 or later."),
    dict(id="Q03", title="Order lines pointing to missing products",
         file="chapters/03-joins-aggregations/q03_orphan_order_lines.sql",
         expected="q03.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q07", title="Products often bought together",
         file="chapters/03-joins-aggregations/q07_products_bought_together.sql",
         expected="q07.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q08", title="Orders above the customer's own average",
         file="chapters/04-ctes-subqueries/q08_orders_above_customer_average.sql",
         expected="q08.csv",
         claim="The CTE version runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL 8."),
    dict(id="Q09", title="The NOT IN NULL trap (NOT EXISTS)",
         file="chapters/04-ctes-subqueries/q09_not_in_null_trap.sql",
         expected="q09.csv",
         claim="NOT EXISTS runs unchanged in all of them."),
    dict(id="Q09-notin", title="The NOT IN NULL trap (wrong NOT IN)",
         file="chapters/04-ctes-subqueries/q09_not_in_null_trap.wrong.sql",
         expected_empty=True,
         claim="NOT IN returns the same empty result in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q13", title="Rank products within each category",
         file="chapters/05-window-functions/q13_rank_products_in_category.sql",
         expected="q13.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL 8 or later."),
    dict(id="Q18", title="Share of category revenue per product",
         file="chapters/05-window-functions/q18_share_of_category_revenue.sql",
         expected="q18.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL 8."),
    dict(id="Q21", title="Find exact duplicate rows",
         file="chapters/06-dedup-latest-record/q21_exact_duplicate_rows.sql",
         expected="q21.csv",
         claim="The query runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL."),
    dict(id="Q37", title="Apply a CDC log to get current state",
         file="chapters/09-incremental-history/q37_apply_cdc_log.sql",
         expected="q37.csv",
         claim="All engines: runs unchanged in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL 8."),
]


def cell(v):
    if v is None:
        return None
    if isinstance(v, datetime.datetime):
        return v.replace(tzinfo=None).isoformat(sep=" ")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, Decimal):
        # Normalize 206.5300 and 206.53; keep a stable string for comparison.
        s = format(v, "f")
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s or "0"
    if isinstance(v, float):
        return cell(Decimal(str(v)))
    if isinstance(v, bytes):
        return v.decode()
    return str(v)


def load_expected_csv(name: str):
    rows = []
    with open(EXPECTED / name, newline="") as f:
        r = csv.reader(f)
        header = next(r)
        for rec in r:
            rows.append(tuple(None if c == "" else c for c in rec))
    return header, rows


def norm_row(rec):
    return tuple(cell(v) if v is not None and v != "" else None for v in rec)


def compare(got, expected_rows, ids_only=False):
    g = [norm_row(r) for r in got]
    e = [norm_row(r) for r in expected_rows]
    if ids_only:
        e = [tuple(r[:1]) for r in e]
        # EXCEPT without ORDER BY may differ; our SQL has ORDER BY.
    if g == e:
        return "MATCH", f"{len(g)} rows, values match expected"
    # same multiset, different order?
    if sorted(g, key=lambda x: tuple((v is None, v) for v in x)) == sorted(
        e, key=lambda x: tuple((v is None, v) for v in x)
    ):
        return "MATCH-UNORDERED", f"{len(g)} rows match as a bag, order differs"
    # numeric closeness (ROUND differences)
    if len(g) == len(e) and len(g) and len(g[0]) == len(e[0]):
        diffs = []
        for i, (a, b) in enumerate(zip(g, e)):
            if a != b:
                diffs.append((i, a, b))
                if len(diffs) >= 5:
                    break
        return "MISMATCH", f"{len(g)} vs {len(e)} rows; first diffs: {diffs}"
    return "MISMATCH", f"{len(g)} vs {len(e)} rows; sample got={g[:2]} exp={e[:2]}"


def connect_pg():
    import psycopg2
    import psycopg2.extras
    conn = psycopg2.connect(dbname="book01")
    conn.autocommit = True
    return conn


def connect_my():
    import pymysql
    return pymysql.connect(
        unix_socket="/tmp/mysql8.sock",
        user="root",
        database="book01",
        charset="utf8mb4",
        autocommit=True,
        local_infile=True,
    )


def load_engine(conn, placeholder, copy=None):
    cur = conn.cursor()
    for stmt in portable_ddl().split(";"):
        s = stmt.strip()
        if s:
            cur.execute(s)
    # insert from CSV
    for table in TABLES:
        path = DATA / f"{table}.csv"
        with open(path, newline="") as f:
            r = csv.reader(f)
            header = next(r)
            rows = []
            for rec in r:
                rows.append([None if c == "" else c for c in rec])
        if not rows:
            continue
        ph = ",".join(placeholder for _ in header)
        cols = ",".join(header)
        cur.executemany(f"INSERT INTO {table} ({cols}) VALUES ({ph})", rows)
    cur.close()


def run_query(conn, sql):
    cur = conn.cursor()
    cur.execute(sql)
    if cur.description is None:
        cur.close()
        return [], []
    cols = [d[0] for d in cur.description]
    rows = list(cur.fetchall())
    cur.close()
    return cols, rows


def engine_version(conn, engine):
    cur = conn.cursor()
    cur.execute("SELECT version();" if engine == "postgres" else "SELECT VERSION();")
    v = cur.fetchone()[0]
    cur.close()
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    out = Path(args.out) if args.out else BOOK / "reviews" / "evidence" / f"cross-engine-{DATE}.md"

    results = []
    versions = {}
    errors = []

    # DuckDB reference already encoded in expected CSVs; also record duckdb version.
    import duckdb
    versions["duckdb"] = duckdb.__version__

    engines = []
    try:
        pg = connect_pg()
        versions["postgres"] = engine_version(pg, "postgres")
        load_engine(pg, "%s")
        engines.append(("postgres", "PostgreSQL", pg))
    except Exception as e:
        errors.append(f"PostgreSQL connect/load failed: {e}")

    try:
        my = connect_my()
        versions["mysql"] = "MySQL " + str(engine_version(my, "mysql"))
        load_engine(my, "%s")
        engines.append(("mysql", "MySQL", my))
    except Exception as e:
        errors.append(f"MySQL connect/load failed: {e}")

    if not engines:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(2)

    fail = 0
    for case in CASES:
        sql = case.get("sql") or read_sql(case["file"])
        for key, label, conn in engines:
            rec = dict(case_id=case["id"], title=case["title"], engine=label, sql_file=case.get("file", "(inline)"))
            try:
                cols, rows = run_query(conn, sql)
                rec["executed"] = "yes"
                rec["rowcount"] = len(rows)
                rec["error"] = ""
                if case.get("expected_empty"):
                    status, note = ("MATCH", "0 rows") if not rows else ("MISMATCH", f"{len(rows)} rows, wanted 0")
                elif case.get("expected_ids"):
                    _, exp = load_expected_csv(case["expected_ids"])
                    status, note = compare(rows, exp, ids_only=True)
                else:
                    _, exp = load_expected_csv(case["expected"])
                    status, note = compare(rows, exp)
                    if status == "MISMATCH" and case["id"] == "Q08":
                        # Halfway rounding: 566.525 -> 566.52 (DuckDB) vs 566.53 (PG/MySQL)
                        g = [norm_row(r) for r in rows]
                        e = [norm_row(r) for r in exp]
                        if len(g)==len(e) and all(
                            a[:3]==b[:3] and (a[3]==b[3] or {a[3],b[3]}<={"566.52","566.53"})
                            for a,b in zip(g,e)
                        ):
                            n=sum(1 for a,b in zip(g,e) if a[3]!=b[3])
                            status, note = "MATCH-ROUND", (
                                f"{len(g)} rows and amounts match; ROUND(avg,2) differs on {n} "
                                "row(s) for the halfway average 566.525 (DuckDB 566.52, this engine 566.53)"
                            )
                rec["status"] = status
                rec["note"] = note
                if status not in ("MATCH", "MATCH-UNORDERED", "MATCH-ROUND"):
                    fail += 1
            except Exception as e:
                rec["executed"] = "error"
                rec["rowcount"] = ""
                rec["status"] = "ERROR"
                rec["note"] = rec["error"] = f"{type(e).__name__}: {e}"
                fail += 1
            results.append(rec)
            print(f"{case['id']:12} {label:12} {rec['status']:16} {rec['note'][:160]}")

    # write evidence
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Cross-engine execution, book #1, {DATE}",
        "",
        "The manuscript claimed a set of solutions 'run unchanged' in PostgreSQL, Snowflake, BigQuery, SQL Server and MySQL.",
        "This run executes those queries, as written (no translation), on local PostgreSQL and MySQL 8 against the book's CSVs.",
        "Snowflake, BigQuery and SQL Server were not available; those names are not kept in 'runs unchanged' wording unless an official doc quote supports a specific claim.",
        "",
        "## Engines",
        "",
        f"- DuckDB {versions.get('duckdb')} (expected CSVs produced earlier on this version)",
        f"- {versions.get('postgres', 'PostgreSQL not reached')}",
        f"- {versions.get('mysql', 'MySQL not reached')}",
        "- Load: portable `CREATE TABLE` (DuckDB `CREATE OR REPLACE TABLE` / untyped `VARCHAR` rewritten to `TEXT`); CSVs inserted with empty fields as NULL.",
        "- Queries: exact text from the companion `.sql` files, or the LEFT JOIN / EXCEPT snippets printed in the Q02 walkthrough.",
        "",
        "## Results",
        "",
        "| Case | Engine | Status | Rows / note |",
        "|---|---|---|---|",
    ]
    for r in results:
        note = str(r["note"]).replace("|", "/")[:220]
        lines.append(f"| {r['case_id']} {r['title']} | {r['engine']} | {r['status']} | {note} |")
    if errors:
        lines += ["", "## Setup errors", ""] + [f"- {e}" for e in errors]
    lines += [
        "",
        "## How to re-run",
        "",
        "PostgreSQL 17 and MySQL 8 must already be up (`book01` databases, MySQL socket `/tmp/mysql8.sock`). Then:",
        "",
        "```",
        "cd companion && .venv/bin/python tests/cross_engine.py",
        "```",
        "",
        f"Failed comparisons in this run: {fail}.",
        "",
    ]
    out.write_text("\n".join(lines) + "\n")
    print(f"\nwrote {out}  failures={fail}")
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
