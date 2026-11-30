"""Regression tests for points the book states in words: change ordering in incremental
loads, the watermark rule, multiset reconciliation, the missing-day check, the Q45 month
list, tie-breaks, and engine behaviour the text relies on.

Test names carry the row id of the review triage (g1, g3, p3, ...) they cover.
Every expected value is written by hand. Fixtures are built per test on an empty
database (the `db` fixture) or read from the practice data (the `full` fixture).
Assumptions about the practice data itself are in test_data_assumptions.py.
"""
from helpers import add, read_sql, simple


# G1, G2, G7: change ordering when applying a batch (Q35, Q37) ------------------------------
# The target keeps the last applied seq per customer. A delete is kept as a tombstone row
# (is_deleted = true) so that an older change replayed later cannot bring the customer back.

STATE_TABLE = """
CREATE TABLE customer_state (
    customer_id INTEGER,
    email VARCHAR,
    city VARCHAR,
    is_deleted BOOLEAN,
    last_seq INTEGER
);
CREATE TABLE batch AS SELECT * FROM customer_changes LIMIT 0;
"""

LATEST_PER_KEY = """
    SELECT seq, customer_id, op, email, city
    FROM (
        SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY customer_id
                ORDER BY seq DESC
            ) AS rn
        FROM batch
    ) AS ranked
    WHERE rn = 1
"""

# Unguarded: take the latest change per key from the batch and apply it.
UNGUARDED_APPLY = f"""
MERGE INTO customer_state AS t
USING ({LATEST_PER_KEY}) AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED THEN
    UPDATE SET email = s.email, city = s.city, last_seq = s.seq
WHEN NOT MATCHED AND s.op <> 'D' THEN
    INSERT (customer_id, email, city, is_deleted, last_seq)
    VALUES (s.customer_id, s.email, s.city, false, s.seq);
"""

# Guarded: apply a change only when its seq is higher than the last applied seq,
# and keep a delete as a tombstone.
GUARDED_APPLY = f"""
MERGE INTO customer_state AS t
USING ({LATEST_PER_KEY}) AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.seq > t.last_seq THEN
    UPDATE SET
        email = s.email,
        city = s.city,
        is_deleted = (s.op = 'D'),
        last_seq = s.seq
WHEN NOT MATCHED THEN
    INSERT (customer_id, email, city, is_deleted, last_seq)
    VALUES (s.customer_id, s.email, s.city, s.op = 'D', s.seq);
"""

CURRENT = """SELECT customer_id, city, last_seq FROM customer_state
             WHERE NOT is_deleted ORDER BY customer_id"""


def load_batch(db, *rows):
    db.execute("DELETE FROM batch")
    add(db, "batch", *rows)


def test_g1_unguarded_merge_lets_a_stale_seq_overwrite_newer_state(db):
    db.execute(STATE_TABLE)
    add(db, "customer_state", dict(customer_id=1, email="b@x.test", city="Berlin",
                                   is_deleted=False, last_seq=100))
    # the lookback re-reads a late row that is older than what the target holds
    load_batch(db, dict(seq=99, customer_id=1, op="U", email="p@x.test", city="Paris",
                        changed_at="2025-03-01 09:00:00"))
    db.execute(UNGUARDED_APPLY)
    assert simple(db, CURRENT) == [(1, "Paris", 99)]           # wrong: went back in time


def test_g1_guarded_merge_keeps_the_newer_state(db):
    db.execute(STATE_TABLE)
    add(db, "customer_state", dict(customer_id=1, email="b@x.test", city="Berlin",
                                   is_deleted=False, last_seq=100))
    load_batch(db, dict(seq=99, customer_id=1, op="U", email="p@x.test", city="Paris",
                        changed_at="2025-03-01 09:00:00"))
    db.execute(GUARDED_APPLY)
    assert simple(db, CURRENT) == [(1, "Berlin", 100)]
    db.execute(GUARDED_APPLY)                                   # rerun changes nothing
    assert simple(db, CURRENT) == [(1, "Berlin", 100)]


def test_g2_replayed_older_insert_resurrects_a_deleted_key_without_a_tombstone(db):
    db.execute(STATE_TABLE)
    insert = dict(seq=50, customer_id=1, op="I", email="r@x.test", city="Rome",
                  changed_at="2025-03-01 08:00:00")
    delete = dict(seq=100, customer_id=1, op="D", email=None, city=None,
                  changed_at="2025-03-01 10:00:00")
    for rows in ([insert], [delete], [insert]):
        load_batch(db, *rows)
        db.execute(UNGUARDED_APPLY)
    assert simple(db, CURRENT) == [(1, "Rome", 50)]             # wrong: back from the dead


def test_g2_tombstone_and_last_seq_prevent_resurrection(db):
    db.execute(STATE_TABLE)
    insert = dict(seq=50, customer_id=1, op="I", email="r@x.test", city="Rome",
                  changed_at="2025-03-01 08:00:00")
    delete = dict(seq=100, customer_id=1, op="D", email=None, city=None,
                  changed_at="2025-03-01 10:00:00")
    for rows in ([insert], [delete], [insert]):
        load_batch(db, *rows)
        db.execute(GUARDED_APPLY)
    assert simple(db, CURRENT) == []
    assert simple(db, "SELECT customer_id, is_deleted, last_seq FROM customer_state") == [
        (1, True, 100)]


def test_g7_guarded_merge_gives_the_same_state_in_any_delivery_order(db):
    db.execute(STATE_TABLE)
    changes = [
        dict(seq=1, customer_id=1, op="I", email="a@x.test", city="Lyon",
             changed_at="2025-03-01 08:00:00"),
        dict(seq=2, customer_id=1, op="U", email="a@x.test", city="Nice",
             changed_at="2025-03-01 09:00:00"),
        dict(seq=3, customer_id=1, op="U", email="a@x.test", city="Oslo",
             changed_at="2025-03-01 10:00:00"),
    ]
    for order in ([0, 1, 2], [2, 0, 1], [1, 2, 0]):
        db.execute("DELETE FROM customer_state")
        for i in order:                                         # one change per batch
            load_batch(db, changes[i])
            db.execute(GUARDED_APPLY)
        assert simple(db, CURRENT) == [(1, "Oslo", 3)], order


# G6: the new watermark comes from every row read, before dedup -----------------------------
NEW_WATERMARK = """
SELECT GREATEST(
    w.last_loaded_at,
    COALESCE((SELECT MAX(changed_at) FROM {source}), w.last_loaded_at)
) AS new_watermark
FROM etl_watermark AS w
WHERE w.table_name = 'customer_changes'
"""


def test_g6_watermark_from_rows_read_not_from_the_reduced_batch(db):
    db.execute(STATE_TABLE)
    add(db, "etl_watermark", dict(table_name="customer_changes",
                                  last_loaded_at="2025-03-01 09:30:00"))
    # seq and clock disagree: the later seq has the earlier timestamp
    load_batch(db,
               dict(seq=10, customer_id=1, op="U", city="A", changed_at="2025-03-01 10:00:00"),
               dict(seq=11, customer_id=1, op="U", city="B", changed_at="2025-03-01 09:00:00"))
    db.execute(f"CREATE TABLE reduced AS SELECT b.* FROM batch AS b "
               f"JOIN ({LATEST_PER_KEY}) AS l ON l.seq = b.seq")
    assert simple(db, "SELECT MAX(changed_at) FROM reduced") == [("2025-03-01 09:00:00",)]
    # max of the reduced batch is older than the stored watermark: GREATEST keeps it from
    # moving backwards, but only the rows read give the right answer
    assert simple(db, NEW_WATERMARK.format(source="reduced")) == [("2025-03-01 09:30:00",)]
    assert simple(db, NEW_WATERMARK.format(source="batch")) == [("2025-03-01 10:00:00",)]


def test_g6_empty_batch_keeps_the_old_watermark(db):
    db.execute(STATE_TABLE)
    add(db, "etl_watermark", dict(table_name="customer_changes",
                                  last_loaded_at="2025-03-01 09:30:00"))
    assert simple(db, NEW_WATERMARK.format(source="batch")) == [("2025-03-01 09:30:00",)]


# G5: Q36 guard against an older staged row (NULL-safe) ----------------------------------------
def guarded_q36():
    sql = read_sql("Q36")
    guarded = sql.replace(
        "WHEN MATCHED AND (",
        "WHEN MATCHED\n AND (s.updated_at > t.updated_at OR t.updated_at IS NULL)\n AND (")
    assert guarded != sql
    return guarded


def test_g5_unguarded_q36_moves_back_in_time(db):
    add(db, "dim_customer", dict(customer_id=1, email="new@x.test", city="Lyon",
                                 updated_at="2025-03-10 00:00:00"))
    add(db, "customers_raw", dict(customer_id=1, email="old@x.test", city="Paris",
                                  updated_at="2025-03-05 00:00:00", ingest_id=1))
    db.execute(read_sql("Q36"))
    assert simple(db, "SELECT city, updated_at FROM dim_customer") == [
        ("Paris", "2025-03-05 00:00:00")]


def test_g5_guarded_q36_keeps_newer_values_and_fills_an_undated_target(db):
    add(db, "dim_customer",
        dict(customer_id=1, email="new@x.test", city="Lyon", updated_at="2025-03-10 00:00:00"),
        dict(customer_id=2, email="b@x.test", city=None, updated_at=None))
    add(db, "customers_raw",
        dict(customer_id=1, email="old@x.test", city="Paris",
             updated_at="2025-03-05 00:00:00", ingest_id=1),
        dict(customer_id=2, email="b@x.test", city="Leeds",
             updated_at="2025-03-06 00:00:00", ingest_id=2))
    db.execute(guarded_q36())
    assert simple(db, "SELECT customer_id, city, updated_at FROM dim_customer "
                      "ORDER BY customer_id") == [
        (1, "Lyon", "2025-03-10 00:00:00"),                     # older source ignored
        (2, "Leeds", "2025-03-06 00:00:00")]                    # undated target updated


def test_g5_guarded_q36_gives_the_same_table_on_the_practice_data(full):
    full.execute(guarded_q36())
    guarded = simple(full, "SELECT * FROM dim_customer ORDER BY customer_id")
    full.execute((read_sql("Q36")))                            # nothing left to change
    assert simple(full, "SELECT * FROM dim_customer ORDER BY customer_id") == guarded


# G8: EXCEPT and daily counts miss a swapped duplicate; the multiset query does not ----------
def test_g8_aab_vs_abb_counterexample(db):
    a = dict(order_id=1, customer_id=7, order_ts="2025-07-17 10:00:00", status="delivered")
    b = dict(order_id=2, customer_id=8, order_ts="2025-07-17 11:00:00", status="pending")
    add(db, "orders", a, a, b)
    add(db, "orders_dw", a, b, b)
    assert simple(db, read_sql("Q41")) == []                    # EXCEPT both ways: empty
    assert simple(db, read_sql("Q41", "counts")) == []          # 3 rows on each side
    assert simple(db, read_sql("Q41", "multiset")) == [
        (1, 7, "2025-07-17 10:00:00", "delivered", 2, 1),
        (2, 8, "2025-07-17 11:00:00", "pending", 1, 2),
    ]


def test_g8_except_all_finds_both_rows_on_duckdb(db):
    a = dict(order_id=1, customer_id=7, order_ts="2025-07-17 10:00:00", status="delivered")
    b = dict(order_id=2, customer_id=8, order_ts="2025-07-17 11:00:00", status="pending")
    add(db, "orders", a, a, b)
    add(db, "orders_dw", a, b, b)
    assert simple(db, "SELECT * FROM orders EXCEPT ALL SELECT * FROM orders_dw") == [
        (1, 7, "2025-07-17 10:00:00", "delivered")]
    assert simple(db, "SELECT * FROM orders_dw EXCEPT ALL SELECT * FROM orders") == [
        (2, 8, "2025-07-17 11:00:00", "pending")]


def test_g8_multiset_treats_nulls_as_equal(db):
    row = dict(order_id=3, customer_id=None, order_ts="2025-07-18 10:00:00", status=None)
    add(db, "orders", row)
    add(db, "orders_dw", row)
    assert simple(db, read_sql("Q41", "multiset")) == []
    add(db, "orders_dw", row)
    assert simple(db, read_sql("Q41", "multiset")) == [
        (3, None, "2025-07-18 10:00:00", None, 1, 2)]


# G9: Q42 volume check cannot see a day with no rows; the missing-day query can ---------------
def test_g9_missing_day_is_not_judged_by_the_volume_check_but_is_found_by_the_spine(db):
    n = 0
    for day in range(1, 11):
        if day == 9:                                            # March 9 has no events at all
            continue
        db.execute(f"""INSERT INTO app_events
            SELECT {n} + i, 1, 'page_view', TIMESTAMP '2025-03-{day:02d} 12:00:00'
            FROM range(100) AS t(i)""")
        n += 100
    volume = simple(db, read_sql("Q42"))
    assert "2025-03-09" not in [r[0] for r in volume]          # no row, so never flagged
    assert [r[3] for r in volume if r[3] not in ("ok", "not enough history")] == []
    assert simple(db, read_sql("Q42", "missing_days")) == [("2025-03-09", 0, "missing day")]


def test_g9_missing_day_query_on_an_empty_table_returns_nothing(db):
    assert simple(db, read_sql("Q42", "missing_days")) == []


# G3: Q45, a calendar month in which nobody was invoiced ------------------------------------
OLD_MONTHS = """months AS (
    SELECT DISTINCT invoice_month
    FROM invoices
),"""


def old_q45():
    sql = read_sql("Q45")
    start = sql.index("-- every calendar month from the first invoice")
    end = sql.index("first_months AS (")
    return sql[:start] + OLD_MONTHS + "\n" + sql[end:]


def add_jan_and_mar_invoices(db):
    add(db, "invoices",
        dict(invoice_id=1, customer_id=1, invoice_month="2025-01-01", amount=100),
        dict(invoice_id=2, customer_id=1, invoice_month="2025-03-01", amount=100))


def test_g3_globally_empty_month_gives_churn_then_reactivation(db):
    add_jan_and_mar_invoices(db)
    # columns: month, new, expansion, contraction, churned, reactivation, ending
    assert simple(db, read_sql("Q45")) == [
        ("2025-01-01", 100.0, 0.0, 0.0, 0.0, 0.0, 100.0),
        ("2025-02-01", 0.0, 0.0, 0.0, -100.0, 0.0, 0.0),
        ("2025-03-01", 0.0, 0.0, 0.0, 0.0, 100.0, 100.0),
    ]


def test_g3_distinct_month_list_calls_it_unchanged(db):
    add_jan_and_mar_invoices(db)
    # February is missing, so March is compared with January: no movement at all
    assert simple(db, old_q45()) == [
        ("2025-01-01", 100.0, 0.0, 0.0, 0.0, 0.0, 100.0),
        ("2025-03-01", 0.0, 0.0, 0.0, 0.0, 0.0, 100.0),
    ]


def test_g3_month_spine_is_a_date_column(db):
    add_jan_and_mar_invoices(db)
    types = db.execute(read_sql("Q45")).description
    assert types[0][1] == "DATE"


def test_g3_month_spine_matches_the_old_list_on_the_practice_data(full):
    assert simple(full, read_sql("Q45")) == simple(full, old_q45())


# G14: Q13, two products with the same name and the same units ------------------------------
def test_g14_q13_row_number_breaks_name_ties_by_product_id(db):
    add(db, "categories", dict(category_id=1, category_name="Kitchen", parent_id=None))
    add(db, "products",
        dict(product_id=20, product_name="Mug", category_id=1),
        dict(product_id=10, product_name="Mug", category_id=1))
    add(db, "orders", dict(order_id=1, customer_id=1, order_ts="2025-03-01 10:00:00",
                           status="delivered"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=20, quantity=5, unit_price=1),
        dict(order_id=1, line_no=2, product_id=10, quantity=5, unit_price=1))
    assert simple(db, read_sql("Q13")) == [
        ("Kitchen", "Mug", 5, 1, 1, 1),
        ("Kitchen", "Mug", 5, 2, 1, 1),
    ]
    with_id = read_sql("Q13").replace("    u.product_name,\n    u.units_sold,",
                                      "    u.product_id,\n    u.units_sold,")
    for _ in range(3):                                          # same answer every run
        assert simple(db, with_id) == [("Kitchen", 10, 5, 1, 1, 1),
                                       ("Kitchen", 20, 5, 2, 1, 1)]


# G15: Q12, a category deeper than the depth limit lands in Unassigned ----------------------
def test_g15_q12_category_below_depth_10_goes_to_unassigned(db):
    # a chain of 11 levels: 1 is the root, 11 is one level too deep
    add(db, "categories", dict(category_id=1, category_name="Root", parent_id=None),
        *[dict(category_id=i, category_name=f"L{i}", parent_id=i - 1) for i in range(2, 12)])
    add(db, "products", dict(product_id=1, product_name="Ten", category_id=10),
        dict(product_id=2, product_name="Eleven", category_id=11))
    add(db, "orders", dict(order_id=1, customer_id=1, order_ts="2025-03-01 10:00:00",
                           status="delivered"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=1, quantity=1, unit_price=30),
        dict(order_id=1, line_no=2, product_id=2, quantity=1, unit_price=20))
    assert simple(db, read_sql("Q12")) == [("Root", 30.0), ("Unassigned", 20.0)]


# P3: DuckDB MERGE with several source rows for one target row ------------------------------
def test_p3_duckdb_merge_with_duplicate_source_keys(db):
    """Records DuckDB 2.0.1 behaviour, which the Q36 text describes: no error, and one of
    the source rows is applied (which one is not guaranteed). If a later DuckDB version
    raises an error here, update the Q36 text."""
    add(db, "dim_customer", dict(customer_id=1, email="old@x.test", city="Lyon"))
    db.execute("CREATE TABLE src AS SELECT * FROM dim_customer LIMIT 0")
    add(db, "src",
        dict(customer_id=1, email="a@x.test", city="A"),
        dict(customer_id=1, email="b@x.test", city="B"))
    db.execute("""
        MERGE INTO dim_customer AS t
        USING src AS s
        ON t.customer_id = s.customer_id
        WHEN MATCHED THEN UPDATE SET city = s.city
        WHEN NOT MATCHED THEN INSERT (customer_id, email, city)
            VALUES (s.customer_id, s.email, s.city)""")       # no exception
    one = simple(db, "SELECT city FROM dim_customer WHERE customer_id = 1")
    assert len(one) == 1 and one[0][0] in {"A", "B"}            # one source row won


# G42: Q24, a NULL field inside a struct key ------------------------------------------------
# Finding (DuckDB 2.0.1): a struct with a NULL field is not NULL, and a NULL field sorts
# above every value, so a key without has_time lets the undated row win. With has_time
# first, the COALESCE sentinel does not change the result: two NULL fields compare as
# equal, so ingest_id decides among undated rows. The book says has_time does the work and
# the sentinel only keeps the key free of NULLs.
def q24_without_sentinel():
    sql = read_sql("Q24")
    out = sql.replace("""'updated_at': COALESCE(
                    updated_at, TIMESTAMP '1900-01-01 00:00:00'
                ),""", "'updated_at': updated_at,")
    assert out != sql
    return out


def test_g42_struct_with_a_null_field_is_not_null_and_sorts_high(db):
    add(db, "customers_raw",
        dict(customer_id=1, email="x@x.test", city="Undated", updated_at=None, ingest_id=1),
        dict(customer_id=1, email="y@x.test", city="Dated",
             updated_at="2025-01-01 00:00:00", ingest_id=2))
    assert simple(db, """SELECT {'updated_at': updated_at} IS NULL FROM customers_raw
                         ORDER BY ingest_id""") == [(False,), (False,)]
    naive = """SELECT arg_max(city, {'updated_at': updated_at, 'ingest_id': ingest_id})
               FROM customers_raw"""
    assert simple(db, naive) == [("Undated",)]
    assert simple(db, read_sql("Q24")) == [(1, "y@x.test", "Dated", "2025-01-01 00:00:00")]
    assert simple(db, q24_without_sentinel()) == [(1, "y@x.test", "Dated",
                                                   "2025-01-01 00:00:00")]


def test_g42_without_the_sentinel_undated_rows_fall_back_to_ingest_id(db):
    add(db, "customers_raw",
        dict(customer_id=1, email="a@x.test", city="A", updated_at=None, ingest_id=1),
        dict(customer_id=1, email="b@x.test", city="B", updated_at=None, ingest_id=2))
    assert simple(db, q24_without_sentinel()) == [(1, "b@x.test", "B", None)]
    assert simple(db, read_sql("Q24")) == [(1, "b@x.test", "B", None)]


def test_g42_without_the_sentinel_q24_still_matches_the_expected_output(full):
    assert sorted(simple(full, q24_without_sentinel())) == sorted(simple(full, read_sql("Q24")))


# G34: cheat sheet 4, arg_max skips NULL values ---------------------------------------------
def test_g34_arg_max_returns_older_status_when_latest_is_null(db):
    db.execute("""CREATE TABLE order_log AS SELECT * FROM (VALUES
        (1, TIMESTAMP '2025-01-01 10:00:00', 'old'),
        (1, TIMESTAMP '2025-01-02 10:00:00', NULL)) AS t(order_id, ts, status)""")
    assert simple(db, "SELECT arg_max(status, ts) FROM order_log GROUP BY order_id") == [
        ("old",)]


# G43: Q19, cheat sheet 3, LAST_VALUE with the default frame and tied ordering values -------
def test_g43_last_value_default_frame_returns_last_peer_on_ties(db):
    db.execute("""CREATE TABLE ev AS SELECT * FROM (VALUES
        (1, TIMESTAMP '2025-01-01 10:00:00', 'a'),
        (2, TIMESTAMP '2025-01-01 10:00:00', 'b'),
        (3, TIMESTAMP '2025-01-01 11:00:00', 'c')) AS t(id, ts, action)""")
    rows = simple(db, """SELECT id, LAST_VALUE(action) OVER (ORDER BY ts) FROM ev
                         ORDER BY id""")
    # the two tied rows are peers: both see the end of the peer group, not themselves
    assert rows[0][1] == rows[1][1] and rows[0][1] in {"a", "b"}
    assert rows[2] == (3, "c")


# G12: cheat sheet 4, sessions with tied timestamps and an id tie-break ---------------------
SESSIONS = """
WITH f AS (
  SELECT user_id, id, ts,
    CASE WHEN ts - LAG(ts) OVER (
        PARTITION BY user_id
        ORDER BY ts, id)
      <= INTERVAL '30 minutes'
    THEN 0 ELSE 1 END AS new_s
  FROM events
)
SELECT user_id, id, SUM(new_s) OVER (
    PARTITION BY user_id
    ORDER BY ts, id
    ROWS UNBOUNDED PRECEDING
  ) AS session_no
FROM f
ORDER BY user_id, id;
"""


def test_g12_sessions_with_tied_timestamps_and_id_tiebreak(db):
    db.execute("""CREATE TABLE events AS SELECT * FROM (VALUES
        (1, 2, TIMESTAMP '2025-01-01 10:00:00'),
        (1, 1, TIMESTAMP '2025-01-01 10:00:00'),
        (1, 3, TIMESTAMP '2025-01-01 11:00:00'),
        (1, 4, TIMESTAMP '2025-01-01 11:00:00'),
        (2, 5, TIMESTAMP '2025-01-01 10:00:00')) AS t(user_id, id, ts)""")
    expected = [(1, 1, 1), (1, 2, 1), (1, 3, 2), (1, 4, 2), (2, 5, 1)]
    for _ in range(3):
        assert simple(db, SESSIONS) == expected


# Rereview-2, 2026-11-28 -------------------------------------------------------------------

def test_r15_duckdb_201_merge_docs_example_does_not_error(db):
    """Official DuckDB 2.0 MERGE docs (accessed 2026-11-28) say this should throw.
    On pinned DuckDB 2.0.1 it does not: one source row is applied. The book states
    both the documented rule and this observed behavior."""
    db.execute("CREATE TABLE target (id INTEGER, v INTEGER)")
    db.execute("INSERT INTO target VALUES (1, 0)")
    db.execute("CREATE TABLE source (id INTEGER, v INTEGER)")
    db.execute("INSERT INTO source VALUES (1, 1), (1, 2)")
    db.execute("""
        MERGE INTO target
        USING source ON target.id = source.id
        WHEN MATCHED THEN UPDATE SET v = source.v
    """)
    one = simple(db, "SELECT v FROM target WHERE id = 1")
    assert len(one) == 1 and one[0][0] in {1, 2}


def test_r12_not_in_matching_value_is_false_even_with_null_in_the_list(db):
    """A value that matches a non-NULL list entry is FALSE, not UNKNOWN, so it
    is still excluded by WHERE. A non-matching value becomes UNKNOWN and is also
    dropped. Both cases return no rows, for different reasons."""
    db.execute("""CREATE TABLE t AS SELECT * FROM (VALUES (5), (9)) AS x(n)""")
    assert simple(db, "SELECT n FROM t WHERE n NOT IN (5, NULL) ORDER BY n") == []
    assert simple(db, "SELECT n FROM t WHERE n NOT IN (1, NULL) ORDER BY n") == []
    # distinguish the two: the matching 5 is FALSE; the non-matching 9 is UNKNOWN
    rows = simple(db, """
        SELECT n,
               (n NOT IN (5, NULL)) IS FALSE AS is_false,
               (n NOT IN (5, NULL)) IS UNKNOWN AS is_unknown
        FROM t ORDER BY n""")
    assert rows == [(5, True, False), (9, False, True)]


def test_r1_timestamp_only_guard_rejects_same_timestamp_with_higher_ingest_id(db):
    add(db, "dim_customer", dict(customer_id=1, email="old@x.test", city="Lyon",
                                 updated_at="2025-03-10 00:00:00"))
    add(db, "customers_raw", dict(customer_id=1, email="new@x.test", city="Paris",
                                  updated_at="2025-03-10 00:00:00", ingest_id=99))
    db.execute(guarded_q36())
    # simplified guard compares timestamps only, so the later ingest is rejected
    assert simple(db, "SELECT city FROM dim_customer") == [("Lyon",)]


def test_r1_timestamp_only_guard_lets_an_undated_source_overwrite_an_undated_target(db):
    add(db, "dim_customer", dict(customer_id=1, email="a@x.test", city="Lyon",
                                 updated_at=None))
    add(db, "customers_raw", dict(customer_id=1, email="b@x.test", city="Paris",
                                  updated_at=None, ingest_id=1))
    db.execute(guarded_q36())
    assert simple(db, "SELECT city FROM dim_customer") == [("Paris",)]


def test_r8_arg_max_skips_null_timestamps_and_is_unstable_on_ties(db):
    db.execute("""CREATE TABLE order_log AS SELECT * FROM (VALUES
        (1, TIMESTAMP '2025-01-01 10:00:00', 'old'),
        (1, NULL, 'new')) AS t(order_id, ts, status)""")
    assert simple(db, "SELECT arg_max(status, ts) FROM order_log GROUP BY order_id") == [
        ("old",)]
    db.execute("DROP TABLE order_log")
    db.execute("""CREATE TABLE order_log AS SELECT * FROM (VALUES
        (1, TIMESTAMP '2025-01-01 10:00:00', 'a'),
        (1, TIMESTAMP '2025-01-01 10:00:00', 'b')) AS t(order_id, ts, status)""")
    one = simple(db, "SELECT arg_max(status, ts) FROM order_log GROUP BY order_id")
    assert len(one) == 1 and one[0][0] in {"a", "b"}
