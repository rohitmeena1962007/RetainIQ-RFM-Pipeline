-- ==============================================================================
-- ONLINE RETAIL ANALYTICS QUERIES
-- 1. Monthly Cohort Retention Matrix Query
-- 2. RFM (Recency, Frequency, Monetary) Customer Segmentation Query
-- ==============================================================================

-- ------------------------------------------------------------------------------
-- QUERY 1: Monthly Cohort Retention Matrix
-- ------------------------------------------------------------------------------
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


-- ------------------------------------------------------------------------------
-- QUERY 2: RFM Customer Segmentation (Recency, Frequency, Monetary)
-- ------------------------------------------------------------------------------
WITH dataset_max_date AS (
    SELECT MAX(invoice_date) AS max_date FROM online_retail_events
),
customer_rfm_raw AS (
    SELECT
        e.customer_id,
        CAST(DATE_PART('day', (SELECT max_date FROM dataset_max_date) - MAX(e.invoice_date)) AS INTEGER) AS recency_days,
        COUNT(DISTINCT e.invoice_no) AS frequency,
        ROUND(SUM(e.total_amount)::NUMERIC, 2) AS monetary,
        MAX(e.country) AS primary_country,
        MAX(e.invoice_date) AS last_purchase_date
    FROM online_retail_events e
    GROUP BY e.customer_id
),
customer_rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        primary_country,
        last_purchase_date,
        -- NTILE(5) for Recency: lower recency_days -> higher score (5 is best, 1 is worst)
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        -- NTILE(5) for Frequency: higher frequency -> higher score (5 is best, 1 is worst)
        NTILE(5) OVER (ORDER BY frequency ASC) AS f_score,
        -- NTILE(5) for Monetary: higher monetary -> higher score (5 is best, 1 is worst)
        NTILE(5) OVER (ORDER BY monetary ASC) AS m_score
    FROM customer_rfm_raw
),
customer_rfm_segmented AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        primary_country,
        last_purchase_date,
        r_score,
        f_score,
        m_score,
        CONCAT(r_score, f_score, m_score) AS rfm_combined_score,
        ROUND((r_score + f_score + m_score)::NUMERIC / 3.0, 2) AS rfm_avg_score,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score >= 2 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1 THEN 'Recent Customers'
            WHEN r_score = 3 AND f_score IN (1, 2) THEN 'Promising'
            WHEN r_score = 3 AND f_score = 3 THEN 'Need Attention'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score <= 2 AND m_score >= 3 THEN 'Cant Lose Them'
            WHEN r_score = 2 AND f_score <= 2 THEN 'About to Sleep'
            WHEN r_score = 1 AND f_score <= 2 THEN 'Lost'
            ELSE 'Others'
        END AS customer_segment
    FROM customer_rfm_scored
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    primary_country,
    last_purchase_date,
    r_score,
    f_score,
    m_score,
    rfm_combined_score,
    rfm_avg_score,
    customer_segment
FROM customer_rfm_segmented
ORDER BY monetary DESC;
