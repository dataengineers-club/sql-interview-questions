# Chapter 5 rules

- Q13: rank by units sold (non-cancelled orders) within the category; ROW_NUMBER breaks ties by product name, then product_id; only products that sold at least once are ranked.
- Q14: report window is March 2025; aggregate to one row per day first; a day whose lines all have unknown prices counts as 0; running total uses an explicit ROWS frame.
- Q15: "top 3 with ties" means RANK() <= 3 by revenue, so every product tied at the cut-off is included and a category may return more than 3 rows; categories with fewer than 3 products return what they have.
- Q16: report window is February 2025; a date spine fills days without orders with 0; the spine starts 6 days early so every reported day has a full 7-day ROWS window; the average is NULL when fewer than 7 days are in the window.
- Q17: a month spine from the first to the last month with sales; a month without sales is 0; growth is NULL for the first month and when the previous month is 0; rounded to 1 decimal.
- Q18: share = product revenue / category revenue * 100, rounded to 1 decimal; NULL when the category total is 0; rounded shares are not forced to add up to exactly 100.
- Q19: order is (event_time, event_id), so event_id breaks timestamp ties; the frame covers the whole partition.
- Q20: completed trips with both timestamps; minutes = (dropoff_at - pickup_at) / 60; PERCENTILE_CONT (interpolated) for the median and the 90th percentile; rounded to 1 decimal.
