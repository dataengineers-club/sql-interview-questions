"""Chapter 3 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple

TS = "2025-01-15 10:00:00"


def shop_basics(db):
    add(db, "categories",
        dict(category_id=1, category_name="Toys"),
        dict(category_id=2, category_name="Books"))
    add(db, "products",
        dict(product_id=10, product_name="Ball", category_id=1, list_price=5),
        dict(product_id=20, product_name="Novel", category_id=2, list_price=12))


# Q01 ---------------------------------------------------------------------------------------
def test_q01_category_with_no_sales_shows_zero(db):
    shop_basics(db)
    add(db, "orders", dict(order_id=1, customer_id=1, order_ts=TS, status="delivered"))
    add(db, "order_items", dict(order_id=1, line_no=1, product_id=10, quantity=2, unit_price=5))
    assert simple(db, read_sql("Q01")) == [("Toys", 10.0), ("Books", 0.0)]


def test_q01_null_price_line_adds_nothing(db):
    shop_basics(db)
    add(db, "orders", dict(order_id=1, customer_id=1, order_ts=TS, status="delivered"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=10, quantity=2, unit_price=5),
        dict(order_id=1, line_no=2, product_id=10, quantity=1, unit_price=None),
        dict(order_id=1, line_no=3, product_id=20, quantity=1, unit_price=None))
    assert simple(db, read_sql("Q01")) == [("Toys", 10.0), ("Books", 0.0)]


def test_q01_cancelled_orders_are_excluded(db):
    shop_basics(db)
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts=TS, status="delivered"),
        dict(order_id=2, customer_id=1, order_ts=TS, status="cancelled"))
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=10, quantity=1, unit_price=5),
        dict(order_id=2, line_no=1, product_id=20, quantity=9, unit_price=12))
    assert simple(db, read_sql("Q01")) == [("Toys", 5.0), ("Books", 0.0)]


# Q02 ---------------------------------------------------------------------------------------
def customers(db, *rows):
    add(db, "customers", *[dict(customer_id=i, customer_name=n) for i, n in rows])


def test_q02_only_cancelled_orders_means_no_valid_order(db):
    customers(db, (1, "Ana"), (2, "Ben"), (3, "Cara"))
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts=TS, status="delivered"),
        dict(order_id=2, customer_id=2, order_ts=TS, status="cancelled"))
    assert simple(db, read_sql("Q02")) == [(2, "Ben"), (3, "Cara")]


def test_q02_duplicate_customer_rows_appear_once(db):
    customers(db, (3, "Cara"), (3, "Cara"))
    assert simple(db, read_sql("Q02")) == [(3, "Cara")]


# Q03 ---------------------------------------------------------------------------------------
def test_q03_null_and_unknown_product_ids_are_labelled_separately(db):
    shop_basics(db)
    add(db, "order_items",
        dict(order_id=1, line_no=1, product_id=10, quantity=1, unit_price=5),
        dict(order_id=1, line_no=2, product_id=None, quantity=1, unit_price=5),
        dict(order_id=1, line_no=3, product_id=77, quantity=1, unit_price=5))
    assert simple(db, read_sql("Q03")) == [
        ("missing product_id", 1, 2, None),
        ("unknown product_id", 1, 3, 77),
    ]


def test_q03_deleted_product_shows_up_as_unknown(db):
    shop_basics(db)
    add(db, "order_items", dict(order_id=5, line_no=1, product_id=20, quantity=1, unit_price=12))
    db.execute("DELETE FROM products WHERE product_id = 20")
    assert simple(db, read_sql("Q03")) == [("unknown product_id", 5, 1, 20)]


# Q04 ---------------------------------------------------------------------------------------
def fan_out_fixture(db):
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts=TS, status="delivered"),
        dict(order_id=2, customer_id=2, order_ts=TS, status="pending"))
    add(db, "order_items",   # order 1: three items worth 60; order 2: one item worth 50
        dict(order_id=1, line_no=1, product_id=10, quantity=1, unit_price=10),
        dict(order_id=1, line_no=2, product_id=10, quantity=1, unit_price=20),
        dict(order_id=1, line_no=3, product_id=10, quantity=1, unit_price=30),
        dict(order_id=2, line_no=1, product_id=10, quantity=1, unit_price=50))
    add(db, "payments",      # order 1 paid in two parts; order 2 not paid
        dict(payment_id=1, order_id=1, amount=25, method="gift_card", paid_ts=TS),
        dict(payment_id=2, order_id=1, amount=35, method="card", paid_ts=TS))


def test_q04_fixed_query_counts_each_order_once(db):
    fan_out_fixture(db)
    assert simple(db, read_sql("Q04")) == [("2025-01-01", 110.0, 60.0)]


def test_q04_wrong_query_double_counts(db):
    fan_out_fixture(db)
    # items x2 (two payments): 120 + 50; payments x3 (three items): 180
    assert simple(db, read_sql("Q04", "wrong")) == [("2025-01-01", 170.0, 180.0)]


def test_q04_wrong_query_is_wrong_on_the_full_data(full):
    right = dict((r[0], r[1]) for r in simple(full, read_sql("Q04")))
    wrong = dict((r[0], r[1]) for r in simple(full, read_sql("Q04", "wrong")))
    assert any(wrong[m] > right[m] for m in right)


# Q05 ---------------------------------------------------------------------------------------
def test_q05_zero_columns_and_unknown_statuses(db):
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts="2025-01-03 09:00:00", status="delivered"),
        dict(order_id=2, customer_id=1, order_ts="2025-01-04 09:00:00", status="delivered"),
        dict(order_id=3, customer_id=1, order_ts="2025-01-05 09:00:00", status=" Delivered "),
        dict(order_id=4, customer_id=1, order_ts="2025-01-06 09:00:00", status="lost"),
        dict(order_id=5, customer_id=1, order_ts="2025-01-07 09:00:00", status=None),
        dict(order_id=6, customer_id=1, order_ts="2025-02-01 09:00:00", status="shipped"))
    # columns: month, pending, shipped, delivered, cancelled, other, total
    assert simple(db, read_sql("Q05")) == [
        ("2025-01-01", 0, 0, 3, 0, 2, 5),
        ("2025-02-01", 0, 1, 0, 0, 0, 1),
    ]


# Q06 ---------------------------------------------------------------------------------------
def test_q06_one_buyer_months_and_no_division_by_zero(db):
    add(db, "orders",
        dict(order_id=1, customer_id=1, order_ts="2025-01-03 09:00:00", status="delivered"),
        dict(order_id=2, customer_id=1, order_ts="2025-01-20 09:00:00", status="shipped"),
        dict(order_id=3, customer_id=2, order_ts="2025-02-03 09:00:00", status="delivered"),
        dict(order_id=4, customer_id=3, order_ts="2025-03-03 09:00:00", status="cancelled"))
    # March has only a cancelled order: no buyers, so no row and no division by zero
    assert simple(db, read_sql("Q06")) == [
        ("2025-01-01", 1, 1, 1.0),
        ("2025-02-01", 1, 0, 0.0),
    ]


# Q07 ---------------------------------------------------------------------------------------
def test_q07_same_product_twice_counts_once_and_ties_are_kept(db):
    add(db, "products", *[dict(product_id=i, product_name=n, category_id=1)
                          for i, n in [(1, "Apple"), (2, "Banana"), (3, "Cherry"), (4, "Date")]])
    lines = []
    for oid in range(1, 9):              # Apple + Banana together in 8 orders
        lines += [(oid, 1), (oid, 2)]
    lines.append((1, 1))                 # Apple twice in order 1
    for oid in range(9, 17):             # Cherry + Date together in 8 orders
        lines += [(oid, 3), (oid, 4)]
    for oid in range(9, 16):             # Apple with Cherry and Date in only 7 orders
        lines.append((oid, 1))
    for oid in range(1, 17):
        add(db, "orders", dict(order_id=oid, customer_id=1, order_ts=TS, status="delivered"))
    for n, (oid, pid) in enumerate(lines):
        add(db, "order_items", dict(order_id=oid, line_no=n, product_id=pid, quantity=1, unit_price=1))
    assert simple(db, read_sql("Q07")) == [("Apple", "Banana", 8), ("Cherry", "Date", 8)]
