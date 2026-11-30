"""Chapter 10 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


# Q40 ---------------------------------------------------------------------------------------
def test_q40_empty_tables_pass(db):
    assert simple(db, read_sql("Q40")) == []


def test_q40_case_whitespace_and_null_statuses_fail(db):
    add(db, "customers",
        dict(customer_id=1, email="a@x.test"), dict(customer_id=2, email=None),
        dict(customer_id=3, email="c@x.test"), dict(customer_id=4, email="c@x.test"),
        dict(customer_id=5, email=None))   # two NULL emails are not a uniqueness failure
    add(db, "orders",
        dict(order_id=1, status="delivered"), dict(order_id=2, status="Shipped"),
        dict(order_id=3, status=" pending"), dict(order_id=4, status=None))
    assert simple(db, read_sql("Q40")) == [
        ("customers.email not null", "2", None),
        ("customers.email not null", "5", None),
        ("customers.email unique", "3", "c@x.test"),
        ("customers.email unique", "4", "c@x.test"),
        ("orders.status accepted values", "2", "Shipped"),
        ("orders.status accepted values", "3", " pending"),
        ("orders.status accepted values", "4", None),
    ]


# Q41 ---------------------------------------------------------------------------------------
def test_q41_duplicates_hidden_by_except_but_caught_by_counts(db):
    row = dict(order_id=1, customer_id=7, order_ts="2025-07-17 10:00:00", status="delivered")
    add(db, "orders", row)
    add(db, "orders_dw", row, row)                # loaded twice into the target
    assert simple(db, read_sql("Q41")) == []      # EXCEPT works on sets
    assert simple(db, read_sql("Q41", "counts")) == [("2025-07-17", 1, 2)]


def test_q41_nulls_compare_as_equal_in_except(db):
    row = dict(order_id=2, customer_id=None, order_ts="2025-07-18 10:00:00", status="pending")
    add(db, "orders", row)
    add(db, "orders_dw", row)
    assert simple(db, read_sql("Q41")) == []
    add(db, "orders_dw", dict(order_id=3, customer_id=None, order_ts="2025-07-18 11:00:00", status="pending"))
    assert simple(db, read_sql("Q41")) == [
        ("unexpected in target", 3, None, "2025-07-18 11:00:00", "pending")]


# Q42 ---------------------------------------------------------------------------------------
def daily_events(db, counts):
    """counts[i] events on day i+1 of March 2025."""
    n = 0
    for day, c in enumerate(counts, 1):
        db.execute(f"""INSERT INTO app_events
            SELECT {n} + i, 1, 'page_view', TIMESTAMP '2025-03-{day:02d} 12:00:00'
            FROM range({c}) AS t(i)""")
        n += c


def test_q42_first_week_has_no_history_then_dips_and_spikes_are_flagged(db):
    daily_events(db, [100] * 8 + [40, 160])
    rows = simple(db, read_sql("Q42"))
    assert [r[3] for r in rows[:7]] == ["not enough history"] * 7
    assert rows[7] == ("2025-03-08", 100, 100.0, "ok")
    assert rows[8] == ("2025-03-09", 40, 100.0, "too low")      # a holiday dip looks the same
    assert rows[9] == ("2025-03-10", 160, 91.4, "too high")     # (6 x 100 + 40) / 7


def test_q42_freshness_boundaries_and_empty_table(db):
    sql = read_sql("Q42", "freshness")
    assert simple(db, sql)[0][2] == "stale (no rows)"
    add(db, "app_events", dict(event_id=1, user_id=1, event_type="page_view", event_time="2025-04-01 00:00:00"))
    assert simple(db, sql)[0][2] == "fresh"       # exactly 6 hours old is still fresh
    db.execute("UPDATE app_events SET event_time = TIMESTAMP '2025-03-31 23:59:59'")
    assert simple(db, sql)[0][2] == "stale"
