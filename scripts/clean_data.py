import os
import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
RAW_CSV_PATH = os.path.join(DATA_DIR, "raw_online_retail.csv")
CLEANED_CSV_PATH = os.path.join(DATA_DIR, "cleaned_online_retail.csv")

def clean_data():
    if not os.path.exists(RAW_CSV_PATH):
        raise FileNotFoundError(f"Raw dataset not found at {RAW_CSV_PATH}. Run scripts/download_data.py first.")

    print(f"Loading raw data from {RAW_CSV_PATH}...")
    df = pd.read_csv(RAW_CSV_PATH, low_memory=False)
    initial_count = len(df)
    print(f"Initial raw record count: {initial_count:,}")

    # Standardize column names
    col_map = {
        'Invoice': 'invoice_no',
        'StockCode': 'stock_code',
        'Description': 'description',
        'Quantity': 'quantity',
        'InvoiceDate': 'invoice_date',
        'Price': 'unit_price',
        'Customer ID': 'customer_id',
        'Country': 'country'
    }
    df = df.rename(columns=col_map)

    # 1. Filter out rows where Customer ID is NULL/NaN
    df = df.dropna(subset=['customer_id'])
    count_after_id = len(df)
    print(f"Records after dropping missing Customer ID: {count_after_id:,} (Removed {initial_count - count_after_id:,})")

    # Format customer_id as string integer (e.g., "13085")
    df['customer_id'] = df['customer_id'].astype(float).astype(int).astype(str)

    # 2. Handle cancellations and returns
    # Identify invoices starting with 'C'
    df['invoice_no'] = df['invoice_no'].astype(str).str.strip()
    is_cancelled = df['invoice_no'].str.upper().str.startswith('C')
    df = df[~is_cancelled]
    count_after_cancellations = len(df)
    print(f"Records after removing cancellations ('C'): {count_after_cancellations:,} (Removed {count_after_id - count_after_cancellations:,})")

    # 3. Remove non-positive quantities and unit prices
    df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce')
    df['unit_price'] = pd.to_numeric(df['unit_price'], errors='coerce')
    df = df[(df['quantity'] > 0) & (df['unit_price'] > 0)]
    count_after_positive = len(df)
    print(f"Records after removing quantity <= 0 or unit_price <= 0: {count_after_positive:,} (Removed {count_after_cancellations - count_after_positive:,})")

    # 4. Standardize InvoiceDate to ISO format YYYY-MM-DD HH:MM:SS
    df['invoice_date'] = pd.to_datetime(df['invoice_date'])
    df['invoice_date'] = df['invoice_date'].dt.strftime('%Y-%m-%d %H:%M:%S')

    # 5. Compute total_amount
    df['total_amount'] = (df['quantity'] * df['unit_price']).round(2)

    # 6. Deduplicate exact duplicate rows
    df = df.drop_duplicates()
    final_count = len(df)
    print(f"Records after exact deduplication: {final_count:,} (Removed {count_after_positive - final_count:,})")

    # Standardize string fields
    df['stock_code'] = df['stock_code'].astype(str).str.strip()
    df['description'] = df['description'].astype(str).str.strip()
    df['country'] = df['country'].astype(str).str.strip()

    # Save to cleaned CSV
    df.to_csv(CLEANED_CSV_PATH, index=False)
    print(f"Successfully exported cleaned data to {CLEANED_CSV_PATH} with {final_count:,} records.")

    unique_customers = df['customer_id'].nunique()
    unique_invoices = df['invoice_no'].nunique()
    total_sales = df['total_amount'].sum()
    print("--- DATA SUMMARY ---")
    print(f"Cleaned Row Count : {final_count:,}")
    print(f"Unique Customers  : {unique_customers:,}")
    print(f"Unique Invoices   : {unique_invoices:,}")
    print(f"Total Sales (£)   : {total_sales:,.2f}")

if __name__ == "__main__":
    clean_data()
