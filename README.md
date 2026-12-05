# SQL Interview Questions for Data Engineers

<p align="center">
  <img src="docs/cover.jpg" alt="Cover of SQL Interview Questions for Data Engineers" width="320">
</p>

Companion repository for the book by [Vincent Charles](#about-the-author) (DataEngineers.club). It holds the practice data, the 45 SQL solutions, and the tests that check them. The book text is not in this repository.

## Get the book

- Kindle: [SQL Interview Questions for Data Engineers](https://www.amazon.com/dp/B0HTKHJ41H) on Amazon
- Paperback: [SQL Interview Questions for Data Engineers (paperback)](https://www.amazon.com/dp/B0HTS1J5RD) on Amazon
- Book page: [dataengineers.club/books/sql-interview-questions](https://dataengineers.club/books/sql-interview-questions?utm_source=github&utm_medium=repo&utm_campaign=book01)

## SQL cheat sheets

The six typographic SQL cheat sheets are not stored here. Download the free PDFs from the [SQL cheat sheet hub](https://dataengineers.club/cheat-sheets/sql?utm_source=github&utm_medium=repo&utm_campaign=book01) (sign up, then download). The HTML reference on that site stays free to read.

## What is in this repository

| Folder or file | What is inside |
| --- | --- |
| `data/` | Seeded generator, five practice datasets as CSV, and `load.sql` |
| `chapters/` | One `.sql` file per exercise (the query printed in the book), plus portable and wrong-query variants and a short `NOTES.md` of the exact rule each exercise uses |
| `tests/` | pytest checks: expected output, edge cases from the book, and an independent re-computation in Python (`tests/VERIFICATION.md`) |
| `docs/EDITIONS.md` | Which version of the code matches your copy of the book |
| `CHANGELOG.md` | Releases and errata |

## Quick start

You need Python 3.10 or newer.

```bash
git clone https://github.com/dataengineers-club/sql-interview-questions
cd sql-interview-questions
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.lock
make test
```

On Windows, type `python` instead of `python3` and activate with `.venv\Scripts\activate` (Command Prompt) or `.venv\Scripts\Activate.ps1` (PowerShell). Without `make`, run the tests with `python -m pytest`.

`make test` runs every check in under a minute. Other commands:

```bash
make data       # regenerate data/*.csv (identical output on every run)
make test       # run all tests (without make: python -m pytest)
make cli-check  # run the command line examples below (needs duckdb on your PATH)
```

## Run any query yourself

With Python, from the repository root:

```python
import duckdb

con = duckdb.connect()                          # in-memory database
con.execute(open("data/load.sql").read())       # loads all five datasets
sql = open("chapters/03-joins-aggregations/q01_revenue_by_category.sql").read()
print(con.sql(sql))
```

With the [DuckDB command line client](https://duckdb.org/docs/installation/), also from the repository root (`data/load.sql` reads the CSV files by their path relative to the root, so it fails from any other folder):

```bash
duckdb practice.duckdb < data/load.sql
duckdb practice.duckdb < chapters/03-joins-aggregations/q01_revenue_by_category.sql
```

Three exercises change data on purpose (Q25 deletes duplicates, Q36 runs a MERGE, Q39 rebuilds a day). Run `data/load.sql` again to get the original tables back; it replaces every table.

## The datasets

All data is synthetic: invented names, `.test` email domains, a fixed random seed. Timestamps are stored without a time zone and mean UTC.

| Dataset | Tables |
| --- | --- |
| shop | categories, products, customers, orders, order_items, payments, orders_dw, daily_revenue |
| app | users, app_events, logins |
| cdc | customers_raw, customer_import, customer_changes, etl_watermark, customer_snapshots, dim_customer |
| subs | plans, subscriptions, invoices |
| rides | drivers, trips, shifts |

## How the tests work

- `tests/test_solutions.py` runs every solution on a fresh in-memory database and compares it with `tests/expected/qNN.csv`. Portable variants must return the same rows, and the three exercises that change data are run twice to show they are safe to rerun.
- `tests/test_chNN_*.py` build tiny tables by hand for every edge case discussed in the book, with the expected answer typed into the test. Where the book shows a wrong query, the test proves it really gives a wrong answer.
- `tests/test_independent.py` compares every expected output with a plain-Python computation that uses no SQL at all.
- `tests/test_review_regressions.py` pins down statements the book makes in words, and `tests/test_data_assumptions.py` checks the assumptions about the practice data that the book states. `tests/test_timings.py` checks that every solution runs in under 5 seconds.

## Found a mistake?

Please open an issue with the exercise ID, the version printed on your copyright page (see `docs/EDITIONS.md`) and what you expected. Confirmed fixes are released as `v1.x` and listed in `CHANGELOG.md`.

## About the author

Vincent Charles is a data leader with experience at Binance and Morpho. He led European data and analytics initiatives at Binance and built the data function from the ground up at Morpho. He is the founder of Unchain Data and DataEngineers.club.

## License

Code and data generator: MIT (see `LICENSE`). The typographic cheat sheets on the site are CC BY-NC-ND 4.0: share them with credit, but do not sell them or share modified versions.
