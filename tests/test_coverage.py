"""Every exercise has hand-written edge-case tests (functions named test_qNN_...)."""
import pathlib
import re

from exercises import IDS

HERE = pathlib.Path(__file__).resolve().parent


def test_every_exercise_has_edge_case_tests():
    names = set()
    for p in HERE.glob("test_ch*.py"):
        names |= set(re.findall(r"^def (test_q\d\d)_", p.read_text(), re.M))
    missing = [q for q in IDS if f"test_{q.lower()}" not in names]
    assert missing == []
