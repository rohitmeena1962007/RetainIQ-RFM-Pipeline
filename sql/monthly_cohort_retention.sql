-- Monthly Cohort Retention Matrix Query
WITH customer_first_purchase AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(invoice_date)) AS cohort_month
    FROM online_retail_events
    GROUP BY customer_id
),
customer_monthly_activity AS (
    SELECT DISTINCT
        e.customer_id,
        fp.cohort_month,
        DATE_TRUNC('month', e.invoice_date) AS active_month,
        CAST(
            (EXTRACT(YEAR FROM DATE_TRUNC('month', e.invoice_date)) - EXTRACT(YEAR FROM fp.cohort_month)) * 12 +
            (EXTRACT(MONTH FROM DATE_TRUNC('month', e.invoice_date)) - EXTRACT(MONTH FROM fp.cohort_month))
            AS INTEGER
        ) AS month_number
    FROM online_retail_events e
    JOIN customer_first_purchase fp ON e.customer_id = fp.customer_id
),
cohort_size AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id) AS total_cohort_customers
    FROM customer_first_purchase
    GROUP BY cohort_month
),
cohort_retention AS (
    SELECT
        ma.cohort_month,
        TO_CHAR(ma.cohort_month, 'YYYY-MM') AS cohort_name,
        ma.month_number,
        cs.total_cohort_customers AS cohort_size,
        COUNT(DISTINCT ma.customer_id) AS active_customers,
        ROUND((COUNT(DISTINCT ma.customer_id)::NUMERIC / cs.total_cohort_customers::NUMERIC) * 100, 2) AS retention_percentage
    FROM customer_monthly_activity ma
    JOIN cohort_size cs ON ma.cohort_month = cs.cohort_month
    GROUP BY ma.cohort_month, cs.total_cohort_customers, ma.month_number
    ORDER BY ma.cohort_month, ma.month_number
)
SELECT
    cohort_name,
    cohort_month,
    month_number,
    cohort_size,
    active_customers,
    retention_percentage
FROM cohort_retention;
