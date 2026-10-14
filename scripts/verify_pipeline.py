import os
import pandas as pd
from sqlalchemy import create_engine, text

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports")

RAW_CSV = os.path.join(DATA_DIR, "raw_online_retail.csv")
CLEANED_CSV = os.path.join(DATA_DIR, "cleaned_online_retail.csv")
COHORT_CSV = os.path.join(EXPORTS_DIR, "cohort_retention_matrix.csv")
RFM_CSV = os.path.join(EXPORTS_DIR, "rfm_customer_segments.csv")

DB_URI = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/online_retail_db")

def run_verification():
    print("=================================================================")
    print("          STARTING PIPELINE VERIFICATION SUITE                   ")
    print("=================================================================")
    passed_tests = 0
    total_tests = 0

    def check(condition, message):
        nonlocal passed_tests, total_tests
        total_tests += 1
        if condition:
            passed_tests += 1
            print(f"[PASS] Check {total_tests}: {message}")
        else:
            print(f"[FAIL] Check {total_tests}: {message}")
            raise AssertionError(f"Verification test failed: {message}")

    # Test 1: File Exists
    check(os.path.exists(RAW_CSV), f"Raw dataset exists at {RAW_CSV}")
    check(os.path.exists(CLEANED_CSV), f"Cleaned dataset exists at {CLEANED_CSV}")
    check(os.path.exists(COHORT_CSV), f"Cohort retention matrix export exists at {COHORT_CSV}")
    check(os.path.exists(RFM_CSV), f"RFM customer segments export exists at {RFM_CSV}")

    # Test 2: Cleaned Data Integrity
    df_clean = pd.read_csv(CLEANED_CSV)
    check(df_clean['customer_id'].isna().sum() == 0, "No null values in customer_id")
    check(not df_clean['invoice_no'].astype(str).str.upper().str.startswith('C').any(), "No cancellation invoices (starting with 'C') in cleaned data")
    check((df_clean['quantity'] > 0).all(), "All quantities are strictly positive (> 0)")
    check((df_clean['unit_price'] > 0).all(), "All unit prices are strictly positive (> 0)")
    check(len(df_clean) > 700000, f"Cleaned row count is expected scale ({len(df_clean):,} rows)")

    # Test 3: PostgreSQL Ingestion Verification
    engine = create_engine(DB_URI)
    with engine.connect() as conn:
        db_count = conn.execute(text("SELECT COUNT(*) FROM online_retail_events;")).scalar()
        db_customers = conn.execute(text("SELECT COUNT(DISTINCT customer_id) FROM online_retail_events;")).scalar()

    check(db_count == len(df_clean), f"PostgreSQL database row count ({db_count:,}) matches cleaned CSV ({len(df_clean):,})")
    check(db_customers == df_clean['customer_id'].nunique(), f"PostgreSQL unique customers count ({db_customers:,}) matches cleaned CSV ({df_clean['customer_id'].nunique():,})")

    # Test 4: Cohort Retention Export Verification
    df_cohort = pd.read_csv(COHORT_CSV)
    m0_retention = df_cohort[df_cohort['month_number'] == 0]['retention_percentage']
    check((m0_retention == 100.0).all(), "Month 0 retention percentage is 100.0% across all cohorts")
    check(len(df_cohort) > 0, f"Cohort retention table contains {len(df_cohort)} rows")

    # Test 5: RFM Segments Verification
    df_rfm = pd.read_csv(RFM_CSV)
    check(len(df_rfm) == db_customers, f"RFM export user count ({len(df_rfm):,}) matches distinct database customers ({db_customers:,})")
    check(df_rfm['r_score'].between(1, 5).all(), "All Recency (r_score) values are between 1 and 5")
    check(df_rfm['f_score'].between(1, 5).all(), "All Frequency (f_score) values are between 1 and 5")
    check(df_rfm['m_score'].between(1, 5).all(), "All Monetary (m_score) values are between 1 and 5")
    check(df_rfm['customer_segment'].isna().sum() == 0, "No unassigned or null customer segments")

    print("\n=================================================================")
    print(f"VERIFICATION COMPLETE: {passed_tests}/{total_tests} CHECKS PASSED SUCCESSFULLY!")
    print("=================================================================")

if __name__ == "__main__":
    run_verification()
