"""Every solution file runs quickly on the practice data (the book says how quickly).
The limit is loose on purpose: it catches a runaway query, not a slow laptop.
Run tests/timings.py to see the numbers."""
from timings import time_all


def test_g56_every_solution_runs_in_under_5_seconds():
    times = time_all()
    assert len(times) > 45
    slow = {name: round(s, 2) for name, s in times.items() if s >= 5}
    assert slow == {}
