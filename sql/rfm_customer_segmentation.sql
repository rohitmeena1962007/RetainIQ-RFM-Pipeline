-- RFM Customer Segmentation (Recency, Frequency, Monetary)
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
