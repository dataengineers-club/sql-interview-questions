# Chapter 7 rules

- Q26: window 2025-12-22 00:00:00 inclusive to 2026-01-05 00:00:00 exclusive; all orders count (any status); ISO weeks start on Monday (date_trunc); Sunday weeks start on the Sunday on or before the date; partial weeks and months at the window edges only count orders inside the window.
- Q27: February 2025, both end dates inclusive; non-cancelled orders; days without orders show 0.
- Q28: event_time is UTC; the business day is the calendar date in America/New_York (DST aware); both counts are shown for every day that appears in either.
- Q29: active on day D when start_date <= D and (end_date IS NULL or end_date > D), i.e. end_date is exclusive; same-day cancels are never active; a customer with overlapping subscriptions counts once.
