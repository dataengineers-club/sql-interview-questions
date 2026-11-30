#!/usr/bin/env python3
"""Time every solution file on the full practice data and print the slowest and the total.

Read-only queries share one in-memory database with the data loaded; the exercises that
change data (Q25, Q36, Q39) get a fresh one each. The time covers running the query and
fetching its rows, not loading the data.
Usage: .venv/bin/python tests/timings.py   (or python tests/timings.py)
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from exercises import MUTATING  # noqa: E402
from helpers import CHAPTERS, full_db, run  # noqa: E402


def time_all():
    """{file name: seconds} for every .sql file under chapters/."""
    out = {}
    shared = full_db()
    for path in sorted(CHAPTERS.glob("*/*.sql")):
        changes_data = f"Q{path.name[1:3]}" in MUTATING
        con = full_db() if changes_data else shared
        start = time.perf_counter()
        run(con, path.read_text())
        out[path.name] = time.perf_counter() - start
        if changes_data:
            con.close()
    shared.close()
    return out


def main():
    times = time_all()
    slowest = max(times, key=times.get)
    print(f"{len(times)} solution files")
    print(f"slowest: {slowest} {times[slowest] * 1000:.1f} ms")
    print(f"total:   {sum(times.values()) * 1000:.1f} ms")


if __name__ == "__main__":
    main()
