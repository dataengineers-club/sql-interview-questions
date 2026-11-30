"""Chapter 6 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, run, simple


def raw(db, *rows):
    add(db, "customers_raw", *[dict(customer_id=c, email=e, city=ci, updated_at=t, ingest_id=i)
                               for c, e, ci, t, i in rows])


# Q21 ---------------------------------------------------------------------------------------
def test_q21_rows_that_differ_only_by_nulls(db):
    t = "2025-01-09 07:45:00"
    raw(db, (1, "a@x.test", None, t, 1), (1, "a@x.test", None, t, 2),      # duplicates
            (2, "b@x.test", None, t, 3), (2, "b@x.test", "Rome", t, 4))    # not duplicates
    assert simple(db, read_sql("Q21")) == [(1, "a@x.test", None, t, 2)]


# Q22 ---------------------------------------------------------------------------------------
SAMPLE_A = [
    (1, "ana@shop.test", "Lisbon", "2025-01-03 10:00:00", 101),
    (1, "ana@shop.test", "Lisbon", "2025-01-03 10:00:00", 102),   # exact copy
    (1, "ana@shop.test", "Porto", "2025-02-01 09:00:00", 140),    # newer version
    (2, "ben@shop.test", "Leeds", "2025-01-05 08:00:00", 103),
    (3, "cy@shop.test", "Austin", "2025-01-07 12:00:00", 110),
    (3, "cy.new@shop.test", "Austin", "2025-01-07 12:00:00", 111),  # same time, later load
    (4, None, "Denver", None, 120),                               # only a NULL timestamp
    (5, "eli@shop.test", "Boston", None, 130),                    # NULL loses to a real time
    (5, "eli@shop.test", "Chicago", "2025-02-20 16:30:00", 125),
    (None, "nobody@shop.test", "Toronto", "2025-02-02 02:02:00", 150),
]
EXPECTED_A = [
    (1, "ana@shop.test", "Porto", "2025-02-01 09:00:00"),
    (2, "ben@shop.test", "Leeds", "2025-01-05 08:00:00"),
    (3, "cy.new@shop.test", "Austin", "2025-01-07 12:00:00"),
    (4, None, "Denver", None),
    (5, "eli@shop.test", "Chicago", "2025-02-20 16:30:00"),
]


def test_q22_copies_same_timestamp_and_null_updated_at(db):
    raw(db, *SAMPLE_A)
    assert simple(db, read_sql("Q22")) == EXPECTED_A


def test_q22_portable_gives_the_same_rows(db):
    raw(db, *SAMPLE_A)
    assert simple(db, read_sql("Q22", "portable")) == EXPECTED_A


# Q23 ---------------------------------------------------------------------------------------
def test_q23_chains_identical_timestamps_and_the_5_second_boundary(db):
    rows = [
        (1, "add_to_cart", "12:00:00"), (2, "add_to_cart", "12:00:03"),
        (3, "add_to_cart", "12:00:06"),                     # chain: only event 1 survives
        (4, "page_view", "12:05:00"), (5, "page_view", "12:05:00"),        # identical
        (6, "view_product", "12:10:00"), (7, "view_product", "12:10:05"),  # exactly 5 s
        (8, "view_product", "12:20:00"), (9, "view_product", "12:20:06"),  # 6 s: both kept
        (10, "purchase", "12:20:01"),                       # other type: kept
    ]
    add(db, "app_events", *[dict(event_id=i, user_id=1, event_type=e, event_time="2025-03-07 " + t)
                            for i, e, t in rows])
    assert [r[0] for r in simple(db, read_sql("Q23"))] == [1, 4, 6, 8, 9, 10]


# Q24 ---------------------------------------------------------------------------------------
TIES = [
    (2, "ben@shop.test", "Seattle", "2025-01-05 08:00:00", 1),
    (2, "ben@shop.test", "Austin", "2025-03-02 08:00:00", 2),
    (7, "gus@shop.test", "Madrid", "2025-02-11 11:00:00", 3),
    (7, "gus@shop.test", "Leeds", "2025-02-11 11:00:00", 4),     # same max time, later load
]


def test_q24_wrong_query_builds_a_row_that_never_existed(db):
    raw(db, *TIES)
    assert simple(db, read_sql("Q24", "wrong")) == [
        (2, "ben@shop.test", "Seattle", "2025-03-02 08:00:00"),
        (7, "gus@shop.test", "Madrid", "2025-02-11 11:00:00"),
    ]


def test_q24_fix_and_portable_take_whole_rows_and_break_ties(db):
    raw(db, *TIES, (4, None, "Denver", None, 5),
        (5, "eli@shop.test", "Boston", None, 7), (5, "eli@shop.test", "Chicago", "2025-02-20 16:30:00", 6))
    expected = [
        (2, "ben@shop.test", "Austin", "2025-03-02 08:00:00"),
        (4, None, "Denver", None),
        (5, "eli@shop.test", "Chicago", "2025-02-20 16:30:00"),
        (7, "gus@shop.test", "Leeds", "2025-02-11 11:00:00"),
    ]
    assert simple(db, read_sql("Q24")) == expected
    assert simple(db, read_sql("Q24", "portable")) == expected


def test_q24_wrong_query_mixes_rows_on_the_full_data(full):
    real = set(simple(full, "SELECT customer_id, email, city, updated_at FROM customers_raw"))
    wrong = simple(full, read_sql("Q24", "wrong"))
    assert (2, "ben@shop.test", "Seattle", "2025-03-02 08:00:00") in wrong
    assert any(r not in real for r in wrong)
    assert all(r in real for r in simple(full, read_sql("Q24")))


# Q25 ---------------------------------------------------------------------------------------
STATE = "SELECT * FROM customer_import ORDER BY customer_id, email"


def import_fixture(db):
    t = "2025-01-03 10:00:00"
    rows = [(1, "a@x.test", "Lisbon", t)] * 3 + [(2, "b@x.test", "Porto", t)] + [(3, "c@x.test", None, t)] * 2
    add(db, "customer_import", *[dict(customer_id=c, email=e, city=ci, updated_at=u) for c, e, ci, u in rows])


EXPECTED_IMPORT = [
    (1, "a@x.test", "Lisbon", "2025-01-03 10:00:00"),
    (2, "b@x.test", "Porto", "2025-01-03 10:00:00"),
    (3, "c@x.test", None, "2025-01-03 10:00:00"),
]


def test_q25_table_without_a_key_keeps_one_copy_and_rerun_deletes_nothing(db):
    import_fixture(db)
    _, first = run(db, read_sql("Q25"))
    assert first == [(3,)]                       # two extra copies of row 1, one of row 3
    assert simple(db, STATE) == EXPECTED_IMPORT
    _, second = run(db, read_sql("Q25"))
    assert second == [(0,)]                      # rerun is safe
    assert simple(db, STATE) == EXPECTED_IMPORT


def test_q25_portable_rebuild_gives_the_same_table_twice(db):
    import_fixture(db)
    run(db, read_sql("Q25", "portable"))
    run(db, read_sql("Q25", "portable"))
    assert simple(db, STATE) == EXPECTED_IMPORT
