#!/usr/bin/env python3
"""Regenerate tests/expected/*.csv from the solution files.
Run only after a deliberate change to the data or a solution, then re-run the
independent checks (tests/test_independent.py) before committing."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import full_db, read_sql, run, write_expected  # noqa: E402
from exercises import IDS, MUTATING, EXTRA, expected_name  # noqa: E402


def result(qid, variant=None):
    con = full_db()
    cols, rows = run(con, read_sql(qid, variant))
    if qid in MUTATING and variant is None:
        cols, rows = run(con, MUTATING[qid])
    return cols, rows


def main():
    for qid in IDS:
        cols, rows = result(qid)
        write_expected(expected_name(qid), cols, rows)
        print(f"{qid}: {len(rows)} rows")
    for qid, variant in EXTRA:
        cols, rows = result(qid, variant)
        write_expected(expected_name(qid, variant), cols, rows)
        print(f"{qid} {variant}: {len(rows)} rows")


if __name__ == "__main__":
    main()
