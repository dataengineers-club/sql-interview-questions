# Chapter 11 rules

- Q43: steps signup, view_product, add_to_cart, purchase; each step is the first such event at or after the previous step's time (same timestamp counts as in order); percentages rounded to 1 decimal.
- Q44: cohort = month of the first non-cancelled order; retention at offset k = share of the cohort with a non-cancelled order in month cohort + k (gaps allowed); NULL when month cohort + k is after the last month in the data.
- Q45: MRR of a customer-month = sum of that month's invoices (so a mid-month plan change shows the prorated mix); every customer is tracked from the first invoice month to the last month in the data, over every calendar month in between (generate_series, so a month in which nobody was invoiced still counts); classification as listed in the file header; movement amounts are the change in MRR (negative for contraction and churn).
