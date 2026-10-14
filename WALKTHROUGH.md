# SaaS & E-commerce Customer Retention & RFM Analytics Pipeline - Walkthrough & Technical Documentation

## Executive Summary
This project delivers a production-grade, end-to-end analytical pipeline designed for **SaaS & E-commerce Customer Retention and RFM (Recency, Frequency, Monetary) Customer Segmentation**. Utilizing the **UCI Online Retail II dataset** (~1.06M raw records), the pipeline automates data ingestion, cleaning, database storage in PostgreSQL, CTE analytical querying, and CSV export for Power BI / Excel dashboarding.

---

## 🏗️ Architecture & Component Overview

```
 ┌────────────────────────────────┐
 │  1. Dataset Acquisition        │ (scripts/download_data.py)
 │     UCI Online Retail II       │ -> Raw CSV (1,067,371 rows)
 └───────────────┬────────────────┘
                 │
                 ▼
 ┌────────────────────────────────┐
 │  2. Python Data Cleaning ETL   │ (scripts/clean_data.py)
 │     Clean, Dedupe, ISO dates   │ -> Cleaned CSV (779,425 rows)
 └───────────────┬────────────────┘
                 │
                 ▼
 ┌────────────────────────────────┐
 │  3. PostgreSQL Database        │ (Docker Container + sql/schema.sql)
 │     online_retail_events       │ -> High-speed COPY Ingestion (12.8s)
 └───────────────┬────────────────┘
                 │
                 ▼
 ┌────────────────────────────────┐
 │  4. Advanced Analytics & CTEs  │ (sql/monthly_cohort_retention.sql &
 │     Cohort Retention & RFM     │  sql/rfm_customer_segmentation.sql)
 └───────────────┬────────────────┘
                 │
                 ▼
 ┌────────────────────────────────┐
 │  5. Exports & Dashboard Ready  │ (exports/cohort_retention_matrix.csv,
 │     Power BI CSV Exports       │  exports/rfm_customer_segments.csv)
 └────────────────────────────────┘
```

---

## 📁 Repository Directory Structure

```
SaaS & E-commerce Customer Retention & RFM Analytics Pipeline/
├── data/
│   ├── raw_online_retail.csv           # Raw dataset (1,067,371 rows)
│   └── cleaned_online_retail.csv       # Cleaned dataset (779,425 rows)
├── scripts/
│   ├── download_data.py                # Dataset downloader & excel extractor
│   ├── clean_data.py                   # Data cleaning ETL pipeline
│   ├── ingest_data.py                  # High-performance PostgreSQL COPY ingestion
│   ├── export_analytics.py             # SQL analytics execution & CSV exporter
│   └── verify_pipeline.py              # Automated 18-point verification test suite
├── sql/
│   ├── schema.sql                      # Database schema and index definitions
│   ├── monthly_cohort_retention.sql    # Monthly cohort retention CTE query
│   ├── rfm_customer_segmentation.sql   # RFM scoring & segmentation CTE query
│   └── analytics_queries.sql           # Unified analytics SQL file
└── exports/
    ├── cohort_retention_matrix.csv     # Raw cohort retention dataset (325 rows)
    ├── cohort_retention_pivot_matrix.csv# Wide retention matrix view for Power BI
    ├── rfm_customer_segments.csv       # Per-customer RFM scores & segments (5,878 rows)
    └── rfm_segment_summary.csv         # Aggregated segment metrics & revenue share
```

---

## 🧹 Data Cleaning Pipeline (`scripts/clean_data.py`)

### Transformation Steps & Metrics:
1. **Initial Raw Record Count:** 1,067,371
2. **Dropped Missing `Customer ID`:** Removed 243,007 rows (Remaining: 824,364)
3. **Removed Cancellation Invoices (starting with 'C'):** Removed 18,744 rows (Remaining: 805,620)
4. **Filtered Non-Positive Quantities / Unit Prices:** Removed 71 rows (Remaining: 805,549)
5. **Exact Deduplication:** Removed 26,124 exact duplicate transactions
6. **Final Cleaned Record Count:** **779,425 rows** (5,878 unique customers, 36,969 unique invoices, **£17,374,804.25 total revenue**)

---

## 🛢️ Database Schema (`sql/schema.sql`)

PostgreSQL Table `online_retail_events`:

| Column Name | Data Type | Constraint | Description |
| :--- | :--- | :--- | :--- |
| `id` | SERIAL | PRIMARY KEY | Auto-incrementing transaction ID |
| `invoice_no` | VARCHAR(20) | NOT NULL | Invoice transaction identifier |
| `stock_code` | VARCHAR(20) | NOT NULL | Item stock product code |
| `description` | TEXT | NULLABLE | Product description |
| `quantity` | INTEGER | NOT NULL | Quantity purchased (> 0) |
| `invoice_date` | TIMESTAMP | NOT NULL | Transaction timestamp |
| `unit_price` | NUMERIC(10,2)| NOT NULL | Price per item (> 0) |
| `customer_id` | VARCHAR(20) | NOT NULL | Unique customer identifier |
| `country` | VARCHAR(100) | NOT NULL | Customer geographic location |
| `total_amount` | NUMERIC(10,2)| NOT NULL | `quantity * unit_price` |

*Indexes created:* `idx_events_customer_id`, `idx_events_invoice_date`, `idx_events_invoice_no`.

---

## 📊 Analytical SQL Queries & Results

### 1. Monthly Cohort Retention Matrix (`sql/monthly_cohort_retention.sql`)
Assigns customers to cohorts based on their initial transaction month (`DATE_TRUNC('month', MIN(invoice_date))`) and tracks retention rates over subsequent relative months (`Month 0` to `Month 24`).

#### Sample Cohort Retention Extract:
| Cohort Name | Cohort Size | Month 0 Retention % | Month 1 Retention % | Month 2 Retention % | Month 3 Retention % |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **2009-12** | 955 | 100.00% | 36.23% | 34.35% | 43.46% |
| **2010-01** | 383 | 100.00% | 21.93% | 30.29% | 31.07% |
| **2010-02** | 374 | 100.00% | 27.54% | 27.01% | 30.48% |
| **2010-03** | 441 | 100.00% | 23.36% | 25.17% | 24.94% |

---

### 2. RFM Customer Segmentation (`sql/rfm_customer_segmentation.sql`)
Evaluates customer value across Recency, Frequency, and Monetary dimensions using window function quintiles (`NTILE(5)`).

#### RFM Segment Summary Breakdown:

| Customer Segment | Customer Count | Total Revenue (£) | Revenue Share (%) | Avg Recency (Days) | Avg Frequency | Avg Spend (£) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 🥇 **Champions** | 1,343 | £11,949,074.51 | **68.77%** | 22.8 | 15.5 | £8,897.30 |
| 🥈 **Loyal Customers** | 1,094 | £2,483,859.08 | **14.30%** | 71.7 | 5.3 | £2,270.44 |
| ⚠️ **At Risk** | 833 | £1,615,045.81 | **9.30%** | 308.2 | 4.1 | £1,938.83 |
| 📈 **Potential Loyalists** | 424 | £406,350.88 | **2.34%** | 42.6 | 2.3 | £958.38 |
| 🚨 **Cant Lose Them** | 242 | £309,833.66 | **1.78%** | 384.8 | 2.0 | £1,280.30 |
| 🚀 **Promising** | 386 | £201,912.33 | **1.16%** | 114.7 | 1.4 | £523.09 |
| ❌ **Lost** | 769 | £187,368.39 | **1.08%** | 448.2 | 1.1 | £243.65 |
| 😴 **About to Sleep** | 508 | £134,088.20 | **0.77%** | 241.1 | 1.2 | £263.95 |
| 🆕 **Recent Customers** | 173 | £43,575.04 | **0.25%** | 40.2 | 1.0 | £251.88 |
| 💡 **Need Attention** | 95 | £38,900.20 | **0.22%** | 108.9 | 3.0 | £409.48 |

---

## 💡 Key Business & Strategic Takeaways

1. **Revenue Concentration (Pareto Principle):**
   - The top segment (**Champions**) accounts for **68.77% of total revenue** (£11.95M out of £17.37M) despite comprising only **22.8% of total customers**.
   - Combined with **Loyal Customers**, top-tier retained buyers drive **83.07%** of overall e-commerce business revenue.

2. **At Risk & Churn Opportunity:**
   - **833 high-frequency customers (£1.62M revenue)** fall into the `At Risk` segment (average recency of 308 days since last purchase).
   - *Actionable Strategy:* Launch targeted re-engagement email flows and personalized discount incentives aimed specifically at `At Risk` and `Cant Lose Them` buyers to recapture lost sales.

3. **Cohort Retention Stability:**
   - Initial month-to-month retention drops significantly between `Month 0` and `Month 1` (averaging ~25-36%), but stabilizes into a core loyal buyer base over subsequent months.

---

## 🧪 Pipeline Verification Suite Results

Running `python scripts/verify_pipeline.py` executes 18 automated checks across all pipeline assets:

```
[PASS] Check 1: Raw dataset exists
[PASS] Check 2: Cleaned dataset exists
[PASS] Check 3: Cohort retention matrix export exists
[PASS] Check 4: RFM customer segments export exists
[PASS] Check 5: No null values in customer_id
[PASS] Check 6: No cancellation invoices (starting with 'C') in cleaned data
[PASS] Check 7: All quantities are strictly positive (> 0)
[PASS] Check 8: All unit prices are strictly positive (> 0)
[PASS] Check 9: Cleaned row count is expected scale (779,425 rows)
[PASS] Check 10: PostgreSQL database row count (779,425) matches cleaned CSV (779,425)
[PASS] Check 11: PostgreSQL unique customers count (5,878) matches cleaned CSV (5,878)
[PASS] Check 12: Month 0 retention percentage is 100.0% across all cohorts
[PASS] Check 13: Cohort retention table contains 325 rows
[PASS] Check 14: RFM export user count (5,878) matches distinct database customers (5,878)
[PASS] Check 15: All Recency (r_score) values are between 1 and 5
[PASS] Check 16: All Frequency (f_score) values are between 1 and 5
[PASS] Check 17: All Monetary (m_score) values are between 1 and 5
[PASS] Check 18: No unassigned or null customer segments

VERIFICATION COMPLETE: 18/18 CHECKS PASSED SUCCESSFULLY!
```
