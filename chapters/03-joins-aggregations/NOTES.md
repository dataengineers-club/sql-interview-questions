# Chapter 3 rules

Shared rule for the shop data: revenue is `quantity * unit_price` over orders whose status is not `'cancelled'`. Lines with a NULL price add nothing.

- Q01: one row per category that has at least one product; categories with products but no sales show 0; categories with no products (parents) are not listed.
- Q02: "no valid order" means no order with a status other than `'cancelled'`; exact duplicate customer rows are shown once (SELECT DISTINCT).
- Q03: an orphan line is a line whose product_id is NULL ("missing product_id") or not found in products ("unknown product_id"); deleted products show up as unknown.
- Q04: monthly item revenue and amount paid over non-cancelled orders; items and payments are each reduced to one row per order before joining; orders without payments count 0 paid.
- Q05: status is compared after TRIM and LOWER; anything else (including NULL) goes to `other`; all statuses are counted, cancelled included.
- Q06: active buyer = customer with at least one non-cancelled order in the month; repeat buyer = 2 or more such orders in the same month; rate rounded to 3 decimals; months without buyers do not appear.
- Q07: pairs counted once per order (each product at most once per order, product_a < product_b), non-cancelled orders only, threshold 8 or more orders; all pairs at the threshold are returned (no LIMIT), so ties are kept.
