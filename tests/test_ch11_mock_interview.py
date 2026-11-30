"""Chapter 11 edge cases. Every expected result below is written by hand."""
from helpers import add, read_sql, simple


# Q43 ---------------------------------------------------------------------------------------
def test_q43_purchase_before_signup_and_repeated_steps(db):
    rows = [
        (1, "purchase", "08:00"), (1, "signup", "08:05"), (1, "view_product", "08:06"),
        (1, "add_to_cart", "08:09"),           # user 1 never buys after signing up
        (2, "signup", "19:00"), (2, "view_product", "19:02"), (2, "view_product", "19:03"),
        (2, "add_to_cart", "19:05"), (2, "add_to_cart", "19:06"),
        (2, "purchase", "19:08"), (2, "purchase", "19:09"),
    ]
    add(db, "app_events", *[dict(event_id=i, user_id=u, event_type=e, event_time=f"2025-03-10 {t}:00")
                            for i, (u, e, t) in enumerate(rows, 1)])
    assert simple(db, read_sql("Q43")) == [
        (1, "signup", 2, None, 100.0),
        (2, "view_product", 2, 100.0, 100.0),
        (3, "add_to_cart", 2, 100.0, 100.0),
        (4, "purchase", 1, 50.0, 50.0),
    ]


# Q44 ---------------------------------------------------------------------------------------
def test_q44_customer_returns_after_a_gap_and_one_user_cohorts(db):
    rows = [(1, 1, "2025-01-05"), (2, 1, "2025-03-20"),   # skips February, returns in March
            (3, 2, "2025-04-02")]                          # April is the last month in the data
    add(db, "orders", *[dict(order_id=o, customer_id=c, order_ts=d + " 10:00:00", status="delivered")
                        for o, c, d in rows])
    assert simple(db, read_sql("Q44")) == [
        ("2025-01-01", 1, 0.0, 100.0, 0.0),
        ("2025-04-01", 1, None, None, None),     # later months are not observed yet
    ]


# Q45 ---------------------------------------------------------------------------------------
def test_q45_reactivation_after_churn_and_mid_month_plan_change(db):
    rows = [
        (1, 1, 1, "2025-01-01", 10), (2, 1, 1, "2025-03-01", 10),           # gone in February
        (3, 2, 2, "2025-01-01", 10),
        (4, 2, 2, "2025-02-01", 5), (5, 2, 3, "2025-02-01", 12.5),          # half basic, half pro
        (6, 2, 3, "2025-03-01", 25),
    ]
    add(db, "invoices", *[dict(invoice_id=i, customer_id=c, subscription_id=s, invoice_month=m, amount=a)
                          for i, c, s, m, a in rows])
    # month, new, expansion, contraction, churned, reactivation, ending MRR
    assert simple(db, read_sql("Q45")) == [
        ("2025-01-01", 20.0, 0.0, 0.0, 0.0, 0.0, 20.0),
        ("2025-02-01", 0.0, 7.5, 0.0, -10.0, 0.0, 17.5),
        ("2025-03-01", 0.0, 7.5, 0.0, 0.0, 10.0, 35.0),
    ]
