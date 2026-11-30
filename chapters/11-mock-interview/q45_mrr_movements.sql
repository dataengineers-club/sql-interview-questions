-- Monthly recurring revenue (MRR) movements.
-- A customer's MRR for a month is the sum of that month's
-- invoices.
-- Each customer-month is compared with the month before and
-- classified:
--   new          no MRR last month and never before
--   reactivation no MRR last month, but had MRR in an
--                earlier month
--   expansion    more than last month
--   contraction  less than last month, but more than 0
--   churn        had MRR last month, none this month
WITH customer_months AS (
    SELECT customer_id, invoice_month, SUM(amount) AS mrr
    FROM invoices
    GROUP BY customer_id, invoice_month
),
-- every calendar month from the first invoice to the last,
-- even a month in which nobody was invoiced
months AS (
    SELECT CAST(m AS DATE) AS invoice_month
    FROM generate_series(
        (SELECT MIN(invoice_month) FROM invoices),
        (SELECT MAX(invoice_month) FROM invoices),
        INTERVAL '1 month'
    ) AS t(m)
),
first_months AS (
    SELECT customer_id, MIN(invoice_month) AS first_month
    FROM customer_months
    GROUP BY customer_id
),
-- every customer for every month since their first invoice,
-- 0 when none
grid AS (
    SELECT
        f.customer_id,
        m.invoice_month,
        COALESCE(cm.mrr, 0) AS mrr
    FROM first_months AS f
    JOIN months AS m
        ON m.invoice_month >= f.first_month
    LEFT JOIN customer_months AS cm
        ON cm.customer_id = f.customer_id
       AND cm.invoice_month = m.invoice_month
),
with_previous AS (
    SELECT
        customer_id,
        invoice_month,
        mrr,
        LAG(mrr, 1, 0) OVER (
            PARTITION BY customer_id
            ORDER BY invoice_month
        ) AS prev_mrr,
        COUNT(CASE WHEN mrr > 0 THEN 1 END) OVER (
            PARTITION BY customer_id
            ORDER BY invoice_month
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS earlier_paid_months
    FROM grid
),
classified AS (
    SELECT
        invoice_month,
        mrr - prev_mrr AS delta,
        CASE
            WHEN prev_mrr = 0
             AND mrr > 0
             AND earlier_paid_months = 0
                THEN 'new'
            WHEN prev_mrr = 0 AND mrr > 0 THEN 'reactivation'
            WHEN prev_mrr > 0 AND mrr = 0 THEN 'churn'
            WHEN mrr > prev_mrr THEN 'expansion'
            WHEN mrr < prev_mrr THEN 'contraction'
            ELSE 'unchanged'
        END AS movement,
        mrr
    FROM with_previous
)
SELECT
    invoice_month AS month,
    SUM(CASE WHEN movement = 'new' THEN delta ELSE 0 END)
        AS new_mrr,
    SUM(CASE WHEN movement = 'expansion' THEN delta ELSE 0 END)
        AS expansion_mrr,
    SUM(CASE WHEN movement = 'contraction' THEN delta ELSE 0 END)
        AS contraction_mrr,
    SUM(CASE WHEN movement = 'churn' THEN delta ELSE 0 END)
        AS churned_mrr,
    SUM(CASE WHEN movement = 'reactivation' THEN delta ELSE 0 END)
        AS reactivation_mrr,
    SUM(mrr) AS ending_mrr
FROM classified
GROUP BY invoice_month
ORDER BY month;
