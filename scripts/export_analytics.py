import os
import pandas as pd
from sqlalchemy import create_engine

SQL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sql")
EXPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")

COHORT_SQL_PATH = os.path.join(SQL_DIR, "monthly_cohort_retention.sql")
RFM_SQL_PATH = os.path.join(SQL_DIR, "rfm_customer_segmentation.sql")

DB_URI = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/online_retail_db")

def export_analytics():
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    engine = create_engine(DB_URI)
    print("Connecting to PostgreSQL database for analytics exports...")

    # Query 1: Cohort Retention
    print(f"Reading Monthly Cohort Retention Query from {COHORT_SQL_PATH}...")
    with open(COHORT_SQL_PATH, "r") as f:
        cohort_query = f.read()

    print("Executing Monthly Cohort Retention Query...")
    cohort_df = pd.read_sql_query(cohort_query, con=engine)

    cohort_raw_path = os.path.join(EXPORTS_DIR, "cohort_retention_matrix.csv")
    cohort_df.to_csv(cohort_raw_path, index=False)
    print(f"Exported Cohort Retention data to {cohort_raw_path} ({len(cohort_df)} rows).")

    # Wide pivot view for Power BI / Excel visualization
    cohort_pivot = cohort_df.pivot(index=['cohort_name', 'cohort_size'], columns='month_number', values='retention_percentage').reset_index()
    cohort_pivot_path = os.path.join(EXPORTS_DIR, "cohort_retention_pivot_matrix.csv")
    cohort_pivot.to_csv(cohort_pivot_path, index=False)
    print(f"Exported Cohort Retention Pivot Matrix to {cohort_pivot_path}.")

    # Query 2: RFM Customer Segmentation
    print(f"Reading RFM Customer Segmentation Query from {RFM_SQL_PATH}...")
    with open(RFM_SQL_PATH, "r") as f:
        rfm_query = f.read()

    print("Executing RFM Customer Segmentation Query...")
    rfm_df = pd.read_sql_query(rfm_query, con=engine)

    rfm_path = os.path.join(EXPORTS_DIR, "rfm_customer_segments.csv")
    rfm_df.to_csv(rfm_path, index=False)
    print(f"Exported RFM Customer Segments to {rfm_path} ({len(rfm_df)} rows).")

    # Segment Summary Table
    segment_summary = rfm_df.groupby('customer_segment').agg(
        customer_count=('customer_id', 'count'),
        avg_recency_days=('recency_days', 'mean'),
        avg_frequency=('frequency', 'mean'),
        avg_monetary=('monetary', 'mean'),
        total_segment_revenue=('monetary', 'sum')
    ).reset_index()
    segment_summary['revenue_share_pct'] = (segment_summary['total_segment_revenue'] / rfm_df['monetary'].sum() * 100).round(2)
    segment_summary['avg_recency_days'] = segment_summary['avg_recency_days'].round(1)
    segment_summary['avg_frequency'] = segment_summary['avg_frequency'].round(1)
    segment_summary['avg_monetary'] = segment_summary['avg_monetary'].round(2)
    segment_summary['total_segment_revenue'] = segment_summary['total_segment_revenue'].round(2)
    segment_summary = segment_summary.sort_values(by='total_segment_revenue', ascending=False)

    summary_path = os.path.join(EXPORTS_DIR, "rfm_segment_summary.csv")
    segment_summary.to_csv(summary_path, index=False)
    print(f"Exported RFM Segment Summary to {summary_path}.")

    print("\n--- EXPORT SUMMARY ---")
    print(f"Cohort Records       : {len(cohort_df)}")
    print(f"RFM Segmented Users  : {len(rfm_df)}")
    print("\nRFM Segments Breakdown:")
    print(segment_summary[['customer_segment', 'customer_count', 'total_segment_revenue', 'revenue_share_pct']].to_string(index=False))

if __name__ == "__main__":
    export_analytics()
