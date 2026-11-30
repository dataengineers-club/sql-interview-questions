"""Chapter 4 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


def order(db, oid, cid, ts, status="delivered", *prices):
    add(db, "orders", dict(order_id=oid, customer_id=cid, order_ts=ts, status=status))
    for n, p in enumerate(prices, 1):
        add(db, "order_items", dict(order_id=oid, line_no=n, product_id=1, quantity=1, unit_price=p))


# Q08 ---------------------------------------------------------------------------------------
def test_q08_single_order_customer_never_above_own_average(db):
    order(db, 1, 1, "2025-01-01 10:00:00", "delivered", 50)
    assert simple(db, read_sql("Q08")) == []


def test_q08_null_amounts_are_ignored(db):
    order(db, 1, 2, "2025-01-01 10:00:00", "delivered", 10)
    order(db, 2, 2, "2025-01-02 10:00:00", "delivered", 20)
    order(db, 3, 2, "2025-01-03 10:00:00", "delivered", 60)
    order(db, 4, 2, "2025-01-04 10:00:00", "delivered", None)   # amount NULL
    # average of 10, 20, 60 is 30; the NULL order is neither averaged nor returned
    assert simple(db, read_sql("Q08")) == [(3, 2, 60.0, 30.0)]


# Q09 ---------------------------------------------------------------------------------------
def two_products(db):
    add(db, "products",
        dict(product_id=1, product_name="Kettle"),
        dict(product_id=2, product_name="Mug"))


def test_q09_subquery_with_only_nulls(db):
    two_products(db)
    add(db, "order_items", dict(order_id=1, line_no=1, product_id=None, quantity=1))
    assert simple(db, read_sql("Q09", "wrong")) == []          # the trap
    assert simple(db, read_sql("Q09")) == [(1, "Kettle"), (2, "Mug")]


def test_q09_empty_subquery_returns_every_product_both_ways(db):
    two_products(db)
    assert simple(db, read_sql("Q09", "wrong")) == [(1, "Kettle"), (2, "Mug")]
    assert simple(db, read_sql("Q09")) == [(1, "Kettle"), (2, "Mug")]


def test_q09_one_null_hides_the_answer_on_the_full_data(full):
    assert simple(full, read_sql("Q09", "wrong")) == []
    assert len(simple(full, read_sql("Q09"))) > 0


# Q10 ---------------------------------------------------------------------------------------
def test_q10_cancelled_first_order_does_not_start_a_cohort(db):
    order(db, 1, 1, "2025-01-31 10:00:00", "cancelled", 10)
    order(db, 2, 1, "2025-02-02 10:00:00", "delivered", 10)
    assert simple(db, read_sql("Q10")) == [("2025-02-01", 1)]


def test_q10_cohort_uses_the_stored_utc_timestamp(db):
    # 02:00 UTC on April 1 is still March 31 in New York; the stored (UTC) month wins
    order(db, 1, 2, "2025-04-01 02:00:00", "delivered", 10)
    assert simple(db, read_sql("Q10")) == [("2025-04-01", 1)]


# Q11 ---------------------------------------------------------------------------------------
def test_q11_missing_prior_day_and_first_week(db):
    order(db, 1, 1, "2025-02-23 10:00:00", "delivered", 30)   # outside the report, used for lookup
    order(db, 2, 1, "2025-03-01 10:00:00", "delivered", 20)   # Feb 22 had no orders
    order(db, 3, 1, "2025-03-02 10:00:00", "delivered", 40)
    order(db, 4, 1, "2025-03-10 10:00:00", "delivered", 100)  # Mar 3 had no orders
    order(db, 5, 1, "2025-03-17 10:00:00", "delivered", 150)
    assert simple(db, read_sql("Q11")) == [
        ("2025-03-01", 20.0, None, None),
        ("2025-03-02", 40.0, 30.0, 10.0),
        ("2025-03-10", 100.0, None, None),
        ("2025-03-17", 150.0, 100.0, 50.0),
    ]


# Q12 ---------------------------------------------------------------------------------------
def test_q12_orphans_and_cycles_go_to_unassigned_and_the_query_ends(db):
    add(db, "categories",
        dict(category_id=1, category_name="Root", parent_id=None),
        dict(category_id=2, category_name="Child", parent_id=1),
        dict(category_id=3, category_name="Grandchild", parent_id=2),
        dict(category_id=4, category_name="Orphan", parent_id=99),
        dict(category_id=5, category_name="LoopA", parent_id=6),
        dict(category_id=6, category_name="LoopB", parent_id=5))
    add(db, "products",
        dict(product_id=1, product_name="p1", category_id=3),
        dict(product_id=2, product_name="p2", category_id=4),
        dict(product_id=3, product_name="p3", category_id=5))
    add(db, "orders", dict(order_id=1, customer_id=1, order_ts="2025-01-01 10:00:00", status="delivered"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=1, quantity=1, unit_price=100),
        dict(order_id=1, line_no=2, product_id=2, quantity=1, unit_price=10),
        dict(order_id=1, line_no=3, product_id=3, quantity=1, unit_price=20))
    assert simple(db, read_sql("Q12")) == [("Root", 100.0), ("Unassigned", 30.0)]
