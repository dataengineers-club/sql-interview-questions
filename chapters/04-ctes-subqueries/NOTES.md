# Chapter 4 rules

- Q08: order amount = sum of its lines (non-cancelled orders); "above average" is strictly greater than the customer's average over orders with a known amount; orders with a NULL amount are neither averaged nor returned.
- Q09: products that appear on no order line at all (any order status); the wrong query uses NOT IN against a column that contains NULL.
- Q10: cohort = calendar month (of the stored UTC timestamp) of the customer's first non-cancelled order.
- Q11: report window is March 2025 (filter applied after the self-join, so March 1 to 7 can look back into February); only days with orders are listed; revenue_last_week and change are NULL when that weekday last week had no orders.
- Q12: categories are walked down from the roots (parent_id IS NULL); categories not reachable from a root (missing parent or a cycle) roll up to 'Unassigned'; a depth limit of 10 is kept as a safety stop.
