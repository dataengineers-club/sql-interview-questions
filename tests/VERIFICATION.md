# Verification

Every exercise is checked three ways:

1. **Expected output.** `tests/expected/qNN.csv` was generated once from the SQL solution (`tests/make_expected.py`). `test_solutions.py` re-runs every solution on a fresh in-memory database and compares (as sets of rows, or in order where the order is part of the answer). Portable variants must give the same rows, and the three data-changing exercises (Q25, Q36, Q39) are run twice to prove they are idempotent.
2. **Independent computation.** `tests/independent.py` re-implements every exercise in plain Python over the CSV files: no SQL, no DuckDB, its own parsing, date and time zone logic (`zoneinfo`), percentile interpolation and rounding. `test_independent.py` compares it with the expected CSVs.
3. **Hand-written edge cases.** `tests/test_chNN_*.py` build tiny tables by hand for every edge case the book discusses, with the expected answer typed into the test, not computed by the query. Where the book shows a wrong query first, the test proves that it really is wrong.

Result: **45 of 45 exercises are independently verified** (all 9 Easy, all 25 Medium, all 11 Hard), plus the three companion queries (`q41_counts`, `q41_multiset`, `q42_freshness`).

Command line examples: verified with DuckDB CLI v2.0.1 on 2026-11-28, run from the repository root (from any other folder `data/load.sql` cannot find the CSV files). `make cli-check` repeats the check whenever `duckdb` is on your PATH: it loads `data/load.sql` into a temporary database file, runs a chapter file, runs the Q36 MERGE, loads the data again and checks that `dim_customer` is back to its 27 rows.

Rounding note: out of 61,472 compared cells, 4 differ by one unit in the last printed decimal. Each is a value that sits exactly on a rounding halfway point (for example 566.525). In binary floating point DuckDB stores 566.525 as 566.52499..., so `ROUND(x, 2)` gives 566.52; the Python check rounds the decimal text and gets 566.53. The comparison allows one unit in the last decimal for this reason; every other cell matches exactly.

| ID | Level | Title | Independent check | Edge-case tests |
| --- | --- | --- | --- | --- |
| Q01 | Easy | Revenue by product category | yes | `test_ch03_joins_aggregations.py::test_q01_category_with_no_sales_shows_zero`<br>`test_ch03_joins_aggregations.py::test_q01_null_price_line_adds_nothing`<br>`test_ch03_joins_aggregations.py::test_q01_cancelled_orders_are_excluded` |
| Q02 | Easy | Customers without a valid order | yes | `test_ch03_joins_aggregations.py::test_q02_only_cancelled_orders_means_no_valid_order`<br>`test_ch03_joins_aggregations.py::test_q02_duplicate_customer_rows_appear_once` |
| Q03 | Easy | Order lines pointing to missing products | yes | `test_ch03_joins_aggregations.py::test_q03_null_and_unknown_product_ids_are_labelled_separately`<br>`test_ch03_joins_aggregations.py::test_q03_deleted_product_shows_up_as_unknown` |
| Q04 | Medium | Revenue double counted after a join (fan-out) | yes | `test_ch03_joins_aggregations.py::test_q04_fixed_query_counts_each_order_once`<br>`test_ch03_joins_aggregations.py::test_q04_wrong_query_double_counts`<br>`test_ch03_joins_aggregations.py::test_q04_wrong_query_is_wrong_on_the_full_data` |
| Q05 | Medium | Monthly orders by status as columns | yes | `test_ch03_joins_aggregations.py::test_q05_zero_columns_and_unknown_statuses` |
| Q06 | Medium | Monthly active buyers and repeat rate | yes | `test_ch03_joins_aggregations.py::test_q06_one_buyer_months_and_no_division_by_zero` |
| Q07 | Medium | Products often bought together | yes | `test_ch03_joins_aggregations.py::test_q07_same_product_twice_counts_once_and_ties_are_kept` |
| Q08 | Easy | Orders above the customer's own average | yes, near-equal 2 cells (566.53 vs 566.52) | `test_ch04_ctes_subqueries.py::test_q08_single_order_customer_never_above_own_average`<br>`test_ch04_ctes_subqueries.py::test_q08_null_amounts_are_ignored` |
| Q09 | Medium | The NOT IN NULL trap | yes | `test_ch04_ctes_subqueries.py::test_q09_subquery_with_only_nulls`<br>`test_ch04_ctes_subqueries.py::test_q09_empty_subquery_returns_every_product_both_ways`<br>`test_ch04_ctes_subqueries.py::test_q09_one_null_hides_the_answer_on_the_full_data` |
| Q10 | Medium | First purchase month cohort sizes | yes | `test_ch04_ctes_subqueries.py::test_q10_cancelled_first_order_does_not_start_a_cohort`<br>`test_ch04_ctes_subqueries.py::test_q10_cohort_uses_the_stored_utc_timestamp` |
| Q11 | Medium | Daily revenue vs same weekday last week | yes | `test_ch04_ctes_subqueries.py::test_q11_missing_prior_day_and_first_week` |
| Q12 | Hard | Roll up revenue through a category tree | yes | `test_ch04_ctes_subqueries.py::test_q12_orphans_and_cycles_go_to_unassigned_and_the_query_ends` |
| Q13 | Easy | Rank products within each category | yes | `test_ch05_window_functions.py::test_q13_ties_and_a_single_product_category` |
| Q14 | Easy | Running total of daily revenue | yes | `test_ch05_window_functions.py::test_q14_duplicate_days_and_null_revenue`<br>`test_ch05_window_functions.py::test_q14_wrong_query_repeats_days` |
| Q15 | Medium | Top 3 products per category, with ties | yes | `test_ch05_window_functions.py::test_q15_four_way_tie_at_rank_three_and_small_category`<br>`test_ch05_window_functions.py::test_q15_portable_handles_the_same_ties` |
| Q16 | Medium | 7-day moving average with missing days | yes | `test_ch05_window_functions.py::test_q16_spine_fills_gaps_and_february_first_has_a_full_window` |
| Q17 | Medium | Month-over-month revenue growth | yes | `test_ch05_window_functions.py::test_q17_first_month_zero_month_and_missing_month` |
| Q18 | Medium | Share of category revenue per product | yes | `test_ch05_window_functions.py::test_q18_zero_total_and_rounding` |
| Q19 | Medium | First and last action per user | yes | `test_ch05_window_functions.py::test_q19_ties_use_event_id_and_single_event_user`<br>`test_ch05_window_functions.py::test_q19_wrong_last_value_returns_the_current_row` |
| Q20 | Hard | Median and 90th percentile trip time per city | yes, near-equal 1 cell (15.5 vs 15.4) | `test_ch05_window_functions.py::test_q20_even_count_null_durations_and_one_trip_city` |
| Q21 | Easy | Find exact duplicate rows | yes | `test_ch06_dedup_latest_record.py::test_q21_rows_that_differ_only_by_nulls` |
| Q22 | Medium | Keep the latest record per customer | yes | `test_ch06_dedup_latest_record.py::test_q22_copies_same_timestamp_and_null_updated_at`<br>`test_ch06_dedup_latest_record.py::test_q22_portable_gives_the_same_rows` |
| Q23 | Medium | Collapse near-duplicate events within 5 seconds | yes | `test_ch06_dedup_latest_record.py::test_q23_chains_identical_timestamps_and_the_5_second_boundary` |
| Q24 | Medium | Why GROUP BY + MAX mixes rows | yes | `test_ch06_dedup_latest_record.py::test_q24_wrong_query_builds_a_row_that_never_existed`<br>`test_ch06_dedup_latest_record.py::test_q24_fix_and_portable_take_whole_rows_and_break_ties`<br>`test_ch06_dedup_latest_record.py::test_q24_wrong_query_mixes_rows_on_the_full_data` |
| Q25 | Hard | Delete duplicates in place | yes | `test_ch06_dedup_latest_record.py::test_q25_table_without_a_key_keeps_one_copy_and_rerun_deletes_nothing`<br>`test_ch06_dedup_latest_record.py::test_q25_portable_rebuild_gives_the_same_table_twice` |
| Q26 | Easy | Orders per day, week and month | yes | `test_ch07_dates_time.py::test_q26_midnight_orders_and_the_week_across_new_year` |
| Q27 | Medium | Fill missing days with zero | yes | `test_ch07_dates_time.py::test_q27_range_with_no_orders_is_all_zeros`<br>`test_ch07_dates_time.py::test_q27_start_and_end_dates_are_inclusive` |
| Q28 | Medium | Report UTC events by local business day | yes | `test_ch07_dates_time.py::test_q28_daylight_saving_day_and_events_near_midnight`<br>`test_ch07_dates_time.py::test_q28_does_not_depend_on_the_session_time_zone` |
| Q29 | Hard | Active subscribers on each day | yes | `test_ch07_dates_time.py::test_q29_open_ended_same_day_cancel_and_overlapping_plans` |
| Q30 | Medium | Consecutive login streaks | yes | `test_ch08_gaps_islands_sessions.py::test_q30_several_logins_a_day_and_single_day_streaks` |
| Q31 | Medium | Longest streak per user | yes | `test_ch08_gaps_islands_sessions.py::test_q31_tied_longest_streaks_and_users_without_logins` |
| Q32 | Medium | Sessionize a clickstream (30-minute timeout) | yes | `test_ch08_gaps_islands_sessions.py::test_q32_exact_30_minutes_ties_and_midnight` |
| Q33 | Hard | Session metrics: duration, depth, bounce rate | yes, near-equal 1 cell (7.9 vs 7.8) | `test_ch08_gaps_islands_sessions.py::test_q33_single_event_sessions_and_sessions_spanning_midnight` |
| Q34 | Hard | Merge overlapping driver shifts | yes | `test_ch08_gaps_islands_sessions.py::test_q34_touching_nested_and_overlapping_shifts` |
| Q35 | Medium | Incremental load with a high-water mark and lookback | yes | `test_ch09_incremental_history.py::test_q35_lookback_catches_late_rows_and_duplicates_collapse`<br>`test_ch09_incremental_history.py::test_q35_late_row_inside_lookback_is_picked_up` |
| Q36 | Medium | Upsert changed rows into a target table | yes | `test_ch09_incremental_history.py::test_q36_duplicate_and_null_source_keys`<br>`test_ch09_incremental_history.py::test_q36_second_run_changes_nothing` |
| Q37 | Hard | Apply a CDC log to get current state | yes | `test_ch09_incremental_history.py::test_q37_insert_delete_insert_and_out_of_order_rows` |
| Q38 | Hard | Build an SCD Type 2 history from daily snapshots | yes | `test_ch09_incremental_history.py::test_q38_back_to_old_value_null_to_value_and_missing_day` |
| Q39 | Medium | Idempotent daily partition rebuild | yes | `test_ch09_incremental_history.py::test_q39_rebuild_twice_gives_the_same_table`<br>`test_ch09_incremental_history.py::test_q39_empty_source_day_leaves_no_row` |
| Q40 | Easy | Not-null, unique and accepted-values checks | yes | `test_ch10_data_quality.py::test_q40_empty_tables_pass`<br>`test_ch10_data_quality.py::test_q40_case_whitespace_and_null_statuses_fail` |
| Q41 | Medium | Reconcile source and target | yes (also `q41_multiset`) | `test_ch10_data_quality.py::test_q41_duplicates_hidden_by_except_but_caught_by_counts`<br>`test_ch10_data_quality.py::test_q41_nulls_compare_as_equal_in_except`<br>`test_review_regressions.py::test_g8_aab_vs_abb_counterexample`<br>`test_review_regressions.py::test_g8_multiset_treats_nulls_as_equal` |
| Q42 | Medium | Freshness and volume anomaly check | yes (also `q42_missing_days`) | `test_review_regressions.py::test_g9_missing_day_is_not_judged_by_the_volume_check_but_is_found_by_the_spine`<br>`test_ch10_data_quality.py::test_q42_first_week_has_no_history_then_dips_and_spikes_are_flagged`<br>`test_ch10_data_quality.py::test_q42_freshness_boundaries_and_empty_table` |
| Q43 | Hard | Signup-to-purchase funnel with ordered steps | yes | `test_ch11_mock_interview.py::test_q43_purchase_before_signup_and_repeated_steps` |
| Q44 | Hard | Monthly retention cohort table | yes | `test_ch11_mock_interview.py::test_q44_customer_returns_after_a_gap_and_one_user_cohorts` |
| Q45 | Hard | Monthly recurring revenue movements | yes | `test_ch11_mock_interview.py::test_q45_reactivation_after_churn_and_mid_month_plan_change` |

## Edge cases covered

| ID | Edge cases from the book |
| --- | --- |
| Q01 | category with no sales; NULL price; cancelled orders excluded |
| Q02 | customer with only cancelled orders; duplicate customer rows |
| Q03 | NULL product_id vs missing product_id; deleted products |
| Q04 | order with 3 items and 2 payments; order with no payment |
| Q05 | month with zero orders of a status; unknown status values |
| Q06 | month with one buyer; divide by zero |
| Q07 | same product twice in one order; ties in top pairs |
| Q08 | customer with one order (never above own average); NULL amounts |
| Q09 | subquery all NULL; empty subquery |
| Q10 | customer whose first order was cancelled; time zone of order timestamp |
| Q11 | missing prior day; first week has no comparison |
| Q12 | cycle in hierarchy (guard depth); orphan category |
| Q13 | ties; category with one product |
| Q14 | duplicate days before aggregation; NULL revenue |
| Q15 | fewer than 3 products; 4-way tie at rank 3 |
| Q16 | first 6 days (partial windows); gaps in data |
| Q17 | first month; previous month zero; missing month in series |
| Q18 | category total zero; rounding so shares sum to 100 |
| Q19 | ties at same timestamp; user with one event |
| Q20 | even count; NULL durations; city with one trip |
| Q21 | rows that differ only by NULLs (GROUP BY treats NULLs as equal) |
| Q22 | exact copies; same timestamp; NULL updated_at |
| Q23 | chain of events 3s apart; identical timestamps |
| Q24 | ties on max timestamp |
| Q25 | table without a primary key; rerun safety |
| Q26 | orders at midnight; week spanning year end |
| Q27 | range with no orders; inclusive end date |
| Q28 | daylight saving change day; events near midnight |
| Q29 | open-ended subscription; same-day cancel; overlapping plans for one user |
| Q30 | multiple logins per day; single-day streak |
| Q31 | user with ties for longest; no logins |
| Q32 | gap exactly 30:00; same-timestamp events; crossing midnight |
| Q33 | single-event sessions have zero duration; sessions spanning days |
| Q34 | touching intervals (end = next start); nested intervals |
| Q35 | late rows older than watermark; duplicate delivery |
| Q36 | source has duplicate keys (MERGE fails or is nondeterministic); NULL keys |
| Q37 | insert-delete-insert for same key; out-of-order sequence |
| Q38 | attribute changes back to old value; NULL-to-value change; missing snapshot day |
| Q39 | rerun twice; empty source day |
| Q40 | empty table passes; case/whitespace in accepted values |
| Q41 | duplicates hidden by EXCEPT (set semantics); NULL comparisons; a duplicate and a missing row that cancel out in the counts ([A,A,B] vs [A,B,B]) |
| Q42 | holiday dips; first week without history; a day with no events at all (missing-day query) |
| Q43 | purchase before signup event; repeated steps |
| Q44 | customer inactive for a month then returns; cohort with one user |
| Q45 | reactivation after churn; plan change mid-month; a calendar month with no invoices at all |

## Regression checks (`tests/test_review_regressions.py`, `tests/test_data_assumptions.py`, `tests/test_timings.py`)

These tests pin down statements the book makes in words. Every expected value is written by hand. The name of each test starts with the review row it covers (g1, g3, p3, ...).

| Check | What it proves |
| --- | --- |
| `test_g1_unguarded_merge_lets_a_stale_seq_overwrite_newer_state` | Applying the latest change per key from a re-read batch moves a customer back in time (Paris/99 over Berlin/100). |
| `test_g1_guarded_merge_keeps_the_newer_state` | Storing `last_seq` in the target and updating only `WHEN MATCHED AND s.seq > t.last_seq` keeps seq 100, also on a rerun. |
| `test_g2_replayed_older_insert_resurrects_a_deleted_key_without_a_tombstone` | Insert (50), delete (100), then the insert replayed: the unguarded merge brings the customer back (Rome/50). |
| `test_g2_tombstone_and_last_seq_prevent_resurrection` | The guarded merge keeps a tombstone with `last_seq = 100`, so the replayed insert is ignored. |
| `test_g7_guarded_merge_gives_the_same_state_in_any_delivery_order` | Three changes delivered in three different orders give the same final state with the guard. |
| `test_g6_watermark_from_rows_read_not_from_the_reduced_batch` | When `seq` and clock disagree, the reduced batch has an older `MAX(changed_at)` than the rows read; the new watermark is `GREATEST(old, MAX(changed_at) of every row read)`. |
| `test_g6_empty_batch_keeps_the_old_watermark` | An empty batch leaves the watermark unchanged. |
| `test_g5_unguarded_q36_moves_back_in_time` | Q36 as printed lets an older source row overwrite a newer target row. |
| `test_g5_guarded_q36_keeps_newer_values_and_fills_an_undated_target` | The NULL-safe guard `AND (s.updated_at > t.updated_at OR t.updated_at IS NULL)` keeps newer values and still updates a target row without a timestamp. |
| `test_g5_guarded_q36_gives_the_same_table_on_the_practice_data` | On the practice data the guard changes nothing. |
| `test_g8_aab_vs_abb_counterexample` | Source [A,A,B] and target [A,B,B]: `EXCEPT` both ways is empty and the daily counts match; the multiset query finds A (2 vs 1) and B (1 vs 2). |
| `test_g8_except_all_finds_both_rows_on_duckdb` | `EXCEPT ALL` in both directions finds both rows on DuckDB. |
| `test_g8_multiset_treats_nulls_as_equal` | The multiset query compares NULLs as equal. |
| `test_g9_missing_day_is_not_judged_by_the_volume_check_but_is_found_by_the_spine` | A day with no events produces no row in the Q42 volume check; `q42_freshness_volume_check.missing_days.sql` reports it with 0 events. |
| `test_g9_missing_day_query_on_an_empty_table_returns_nothing` | The missing-day query on an empty table returns no rows (freshness covers that case). |
| `test_g3_globally_empty_month_gives_churn_then_reactivation` | Q45 with a month in which nobody was invoiced reports churn, then reactivation. |
| `test_g3_distinct_month_list_calls_it_unchanged` | The earlier `SELECT DISTINCT invoice_month` version skips that month and sees no movement. |
| `test_g3_month_spine_is_a_date_column` | The month spine is cast to `DATE`. |
| `test_g3_month_spine_matches_the_old_list_on_the_practice_data` | Both month lists give the same answer on the practice data. |
| `test_g14_q13_row_number_breaks_name_ties_by_product_id` | Two products with the same name and units get row numbers 1 and 2, in `product_id` order, on every run. |
| `test_g15_q12_category_below_depth_10_goes_to_unassigned` | A category one level below the depth limit rolls up to `Unassigned`. |
| `test_p3_duckdb_merge_with_duplicate_source_keys` | DuckDB 2.0.1: two source rows for one target row raise no error and one of them is applied. |
| `test_g42_struct_with_a_null_field_is_not_null_and_sorts_high` | A struct with a NULL field is not NULL, and the NULL field sorts above every value, so without `has_time` the undated row wins. |
| `test_g42_without_the_sentinel_undated_rows_fall_back_to_ingest_id` | With `has_time` first, removing the `COALESCE` sentinel does not change the result: two NULL fields compare as equal and `ingest_id` decides. |
| `test_g42_without_the_sentinel_q24_still_matches_the_expected_output` | Same result on the practice data with and without the sentinel. |
| `test_g34_arg_max_returns_older_status_when_latest_is_null` | `arg_max(status, ts)` skips a NULL status and returns the older value. |
| `test_g43_last_value_default_frame_returns_last_peer_on_ties` | With tied ordering values, `LAST_VALUE` with the default frame returns the same value for both tied rows (the end of the peer group). |
| `test_g12_sessions_with_tied_timestamps_and_id_tiebreak` | Sessionizing with an id tie-break gives the same session numbers on every run, starting at 1. |
| `test_data_assumptions.py` (13 tests) | Assumptions about the practice data stated in the book: no NULL `customer_id` or `order_ts` in `orders`; no dirty variant of `cancelled` and the exact set of status values; every order has a line; no completed trip ends before pickup; no fractional seconds in `trips` and `app_events`; no shift has a NULL or reversed time; no customer id has two names; exactly one `etl_watermark` row per table; 2025-05-08 is the only day without a snapshot and no customer disappears from the snapshots; product names are unique within a category; the category tree is shallower than the depth limit. |
| `test_timings.py::test_g56_every_solution_runs_in_under_5_seconds` | Every solution file runs in under 5 seconds on the practice data. `python tests/timings.py` prints the slowest file and the total. |
