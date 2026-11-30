"""Expected outputs agree with an independent plain-Python computation over the CSVs."""
import pytest

from helpers import norm, read_expected
from independent import ANSWERS


def same(a, b):
    """Equal as canonical strings, or numerically equal within one unit of the
    last printed decimal (two roundings of the same number may differ there)."""
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    decimals = len(b.split(".")[1]) if "." in b else 0
    return abs(x - y) <= max(1e-6, 1.01 * 10 ** -max(decimals, 1))


@pytest.mark.parametrize("name", sorted(ANSWERS))
def test_expected_output_matches_independent_python(name):
    _, expected = read_expected(name)
    got = sorted(tuple(norm(v) for v in row) for row in ANSWERS[name]())
    expected = sorted(expected)
    assert len(got) == len(expected), f"{name}: {len(got)} rows vs {len(expected)} expected"
    for g, e in zip(got, expected):
        assert len(g) == len(e) and all(same(x, y) for x, y in zip(g, e)), f"{name}: {g} != {e}"
