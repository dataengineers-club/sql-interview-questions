import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from helpers import empty_db, full_db  # noqa: E402


@pytest.fixture
def db():
    """Fresh in-memory DuckDB with every table created and empty."""
    con = empty_db()
    yield con
    con.close()


@pytest.fixture
def full():
    """Fresh in-memory DuckDB with the full practice data loaded from data/load.sql."""
    con = full_db()
    yield con
    con.close()
