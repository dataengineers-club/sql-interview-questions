"""Every solution file produces exactly the stored expected output on the full data."""
import pytest

from exercises import EXTRA, IDS, MUTATING, ORDERED, PORTABLE, expected_name
from helpers import CHAPTERS, norm_rows, read_expected, read_sql, run, sql_file


def compare(qid, cols, rows, name):
    exp_cols, exp_rows = read_expected(name)
    assert cols == exp_cols
    got = norm_rows(rows)
    if qid in ORDERED:
        assert got == exp_rows
    else:
        assert sorted(got) == sorted(exp_rows)


def solve(con, qid, variant=None):
    cols, rows = run(con, read_sql(qid, variant))
    if qid in MUTATING:
        cols, rows = run(con, MUTATING[qid])
    return cols, rows


@pytest.mark.parametrize("qid", IDS)
def test_solution_matches_expected(qid, full):
    cols, rows = solve(full, qid)
    compare(qid, cols, rows, expected_name(qid))


@pytest.mark.parametrize("qid,variant", sorted(EXTRA))
def test_extra_query_matches_expected(qid, variant, full):
    cols, rows = run(full, read_sql(qid, variant))
    compare(qid, cols, rows, expected_name(qid, variant))


@pytest.mark.parametrize("qid", PORTABLE)
def test_portable_variant_gives_same_answer(qid, full):
    cols, rows = solve(full, qid, "portable")
    compare(qid, cols, rows, expected_name(qid))


@pytest.mark.parametrize("qid", sorted(MUTATING))
def test_mutation_is_idempotent(qid, full):
    """Running the statement twice leaves the table exactly as running it once."""
    run(full, read_sql(qid))
    cols, rows = solve(full, qid)
    compare(qid, cols, rows, expected_name(qid))


def test_every_exercise_has_exactly_one_main_file():
    for qid in IDS:
        assert sql_file(qid).exists()


def test_no_stray_sql_files():
    allowed = {None, "portable", "wrong", "counts", "multiset", "freshness", "missing_days"}
    for p in CHAPTERS.glob("*/*.sql"):
        parts = p.name.split(".")
        variant = parts[1] if len(parts) == 3 else None
        assert variant in allowed, p.name
        assert p.name[:1] == "q" and p.name[1:3].isdigit(), p.name


def test_solution_files_are_tidy():
    """Printed code: ends with a semicolon, no tabs, no trailing spaces, lines fit the page."""
    for p in CHAPTERS.glob("*/*.sql"):
        text = p.read_text()
        assert text.rstrip().endswith(";"), p.name
        for n, line in enumerate(text.splitlines(), 1):
            assert "\t" not in line, f"{p.name}:{n} tab"
            assert line == line.rstrip(), f"{p.name}:{n} trailing space"
            assert len(line) <= 66, f"{p.name}:{n} is {len(line)} chars (max 66 fits the 6x9 page)"
