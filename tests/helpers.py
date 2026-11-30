"""Shared helpers for the tests: find solution files, build databases, normalise results."""
import csv
import datetime as dt
import pathlib
from decimal import Decimal

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHAPTERS = ROOT / "chapters"
DATA = ROOT / "data"
EXPECTED = ROOT / "tests" / "expected"


def sql_file(qid, variant=None):
    """Path of the solution file for an exercise id like 'Q07'.
    variant: None for the main solution, or 'portable', 'wrong', 'counts', 'multiset', 'freshness', 'missing_days'."""
    n = qid[1:].zfill(2)
    hits = []
    for p in CHAPTERS.glob(f"*/q{n}_*.sql"):
        parts = p.name.split(".")
        v = parts[1] if len(parts) == 3 else None
        if v == variant:
            hits.append(p)
    if len(hits) != 1:
        raise FileNotFoundError(f"{qid} variant={variant}: found {hits}")
    return hits[0]


def read_sql(qid, variant=None):
    return sql_file(qid, variant).read_text()


def connect():
    con = duckdb.connect(":memory:")
    con.execute("SET TimeZone = 'UTC'")
    return con


def full_db():
    """Fresh in-memory database with all five datasets loaded from data/load.sql."""
    con = connect()
    text = (DATA / "load.sql").read_text().replace("FROM 'data/", f"FROM '{DATA}/")
    con.execute(text)
    return con


def empty_db():
    """Fresh database with every table created but empty (for hand-built fixtures)."""
    con = connect()
    con.execute((DATA / "schema.sql").read_text())
    return con


def add(con, table, *rows):
    """Insert rows given as dicts; columns not mentioned are NULL."""
    for r in rows:
        cols = ", ".join(r)
        marks = ", ".join("?" for _ in r)
        con.execute(f"INSERT INTO {table} ({cols}) VALUES ({marks})", list(r.values()))


def run(con, sql):
    """Run a (possibly multi-statement) SQL text and return (columns, rows) of the last statement."""
    cur = con.execute(sql)
    if cur.description is None:
        return [], []
    return [d[0] for d in cur.description], cur.fetchall()


def norm(v):
    """One canonical string per value, used both for expected CSVs and comparisons."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        s = f"{v:.6f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    if isinstance(v, Decimal):
        s = format(v, "f")
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    if isinstance(v, dt.datetime):
        return v.isoformat(sep=" ")
    if isinstance(v, dt.date):
        return v.isoformat()
    return str(v)


def norm_rows(rows):
    return [tuple(norm(v) for v in r) for r in rows]


def simple(con, sql):
    """Rows as plain Python values that are easy to write by hand in a test:
    Decimal -> float, dates and timestamps -> ISO strings."""
    _, rows = run(con, sql)
    out = []
    for r in rows:
        vals = []
        for v in r:
            if isinstance(v, Decimal):
                v = float(v)
            elif isinstance(v, float):
                v = round(v, 6)
            elif isinstance(v, dt.datetime):
                v = v.isoformat(sep=" ")
            elif isinstance(v, dt.date):
                v = v.isoformat()
            vals.append(v)
        out.append(tuple(vals))
    return out


def read_expected(name):
    with open(EXPECTED / f"{name}.csv", newline="") as f:
        r = csv.reader(f)
        header = next(r)
        return header, [tuple(row) for row in r]


def write_expected(name, columns, rows):
    EXPECTED.mkdir(parents=True, exist_ok=True)
    with open(EXPECTED / f"{name}.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns)
        w.writerows(norm_rows(rows))
