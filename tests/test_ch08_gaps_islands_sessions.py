"""Chapter 8 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


def logins(db, user_id, *timestamps):
    for ts in timestamps:
        n = db.execute("SELECT COUNT(*) FROM logins").fetchone()[0] + 1
        add(db, "logins", dict(login_id=n, user_id=user_id, login_ts=ts))


def events(db, rows):
    add(db, "app_events", *[dict(event_id=i, user_id=u, event_type="page_view", event_time=t)
                            for i, u, t in rows])


# Q30 ---------------------------------------------------------------------------------------
def test_q30_several_logins_a_day_and_single_day_streaks(db):
    logins(db, 1, "2025-02-01 08:00:00", "2025-02-01 21:00:00", "2025-02-02 09:00:00",
           "2025-02-03 09:00:00", "2025-02-05 09:00:00")
    assert simple(db, read_sql("Q30")) == [
        (1, "2025-02-01", "2025-02-03", 3),
        (1, "2025-02-05", "2025-02-05", 1),
    ]


# Q31 ---------------------------------------------------------------------------------------
def test_q31_tied_longest_streaks_and_users_without_logins(db):
    add(db, "users", dict(user_id=1, user_name="Ana"), dict(user_id=2, user_name="Ben"))
    logins(db, 1, *[f"2025-02-{d:02d} 08:00:00" for d in (1, 2, 3, 10, 11, 12, 20)])
    assert simple(db, read_sql("Q31")) == [
        (1, 3, "2025-02-01"),      # two 3-day streaks: the earlier one is reported
        (2, 0, None),
    ]


# Q32 ---------------------------------------------------------------------------------------
SAMPLE_B = [
    (1, 10, "2025-03-01 09:00:00"), (2, 10, "2025-03-01 09:10:00"),
    (3, 10, "2025-03-01 09:40:00"),    # exactly 30 minutes: same session
    (4, 10, "2025-03-01 10:10:01"),    # 30 min 1 s: new session
    (5, 10, "2025-03-01 10:10:01"),    # same timestamp as event 4
    (6, 20, "2025-03-01 23:50:00"), (7, 20, "2025-03-02 00:05:00"),   # crosses midnight
    (8, 30, "2025-03-01 12:00:00"),    # single event
]


def test_q32_exact_30_minutes_ties_and_midnight(db):
    events(db, SAMPLE_B)
    got = [(r[0], r[1], r[3]) for r in simple(db, read_sql("Q32"))]   # user, event, session
    assert got == [(10, 1, 1), (10, 2, 1), (10, 3, 1), (10, 4, 2), (10, 5, 2),
                   (20, 6, 1), (20, 7, 1), (30, 8, 1)]


# Q33 ---------------------------------------------------------------------------------------
def test_q33_single_event_sessions_and_sessions_spanning_midnight(db):
    events(db, [(1, 1, "2025-03-01 23:50:00"), (2, 1, "2025-03-02 00:05:00"),
                (3, 2, "2025-03-01 12:00:00")])
    # two sessions, both started Mar 1: 15 min with 2 events, and 0 min with 1 event (bounce)
    assert simple(db, read_sql("Q33")) == [("2025-03-01", 2, 7.5, 1.5, 50.0)]


# Q34 ---------------------------------------------------------------------------------------
def test_q34_touching_nested_and_overlapping_shifts(db):
    rows = [
        ("2025-01-20 08:00:00", "2025-01-20 12:00:00"),
        ("2025-01-20 12:00:00", "2025-01-20 16:00:00"),   # touches: merged
        ("2025-01-21 08:00:00", "2025-01-21 18:00:00"),
        ("2025-01-21 10:00:00", "2025-01-21 12:00:00"),   # nested
        ("2025-01-21 13:00:00", "2025-01-21 14:00:00"),   # after a nested shift, still inside
        ("2025-01-21 19:00:00", "2025-01-21 21:00:00"),   # separate block
    ]
    add(db, "shifts", *[dict(shift_id=i, driver_id=1, shift_start=s, shift_end=e)
                        for i, (s, e) in enumerate(rows, 1)])
    assert simple(db, read_sql("Q34")) == [
        (1, "2025-01-20 08:00:00", "2025-01-20 16:00:00", 2),
        (1, "2025-01-21 08:00:00", "2025-01-21 18:00:00", 3),
        (1, "2025-01-21 19:00:00", "2025-01-21 21:00:00", 1),
    ]
