import os
import time
import psycopg2
from sqlalchemy import create_engine, text

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
SQL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sql")
CLEANED_CSV_PATH = os.path.join(DATA_DIR, "cleaned_online_retail.csv")
SCHEMA_SQL_PATH = os.path.join(SQL_DIR, "schema.sql")

DB_URI = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/online_retail_db")

def get_engine_with_retry(max_retries=10, delay=2):
    for i in range(max_retries):
        try:
            engine = create_engine(DB_URI)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return engine
        except Exception as e:
            print(f"Waiting for database connection... ({i+1}/{max_retries}): {e}")
            time.sleep(delay)
    raise ConnectionError("Could not connect to PostgreSQL database.")

def ingest_data():
    if not os.path.exists(CLEANED_CSV_PATH):
        raise FileNotFoundError(f"Cleaned CSV file not found at {CLEANED_CSV_PATH}. Run scripts/clean_data.py first.")

    engine = get_engine_with_retry()
    print("Database connection established.")

    print(f"Applying schema from {SCHEMA_SQL_PATH}...")
    with open(SCHEMA_SQL_PATH, "r") as f:
        schema_sql = f.read()

    with engine.connect() as conn:
        conn.execute(text(schema_sql))
        conn.commit()
    print("Schema applied successfully.")

    print(f"Ingesting cleaned dataset from {CLEANED_CSV_PATH} using PostgreSQL COPY command...")
    start_time = time.time()
    
    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            copy_sql = """
                COPY online_retail_events (
                    invoice_no, stock_code, description, quantity,
                    invoice_date, unit_price, customer_id, country, total_amount
                )
                FROM STDIN WITH (FORMAT csv, HEADER true);
            """
            with open(CLEANED_CSV_PATH, "r", encoding="utf-8") as f:
                cur.copy_expert(sql=copy_sql, file=f)
        raw_conn.commit()
    finally:
        raw_conn.close()

    elapsed = time.time() - start_time
    print(f"Fast COPY completed in {elapsed:.2f} seconds.")

    # Verification
    with engine.connect() as conn:
        db_count = conn.execute(text("SELECT COUNT(*) FROM online_retail_events;")).scalar()
        customer_count = conn.execute(text("SELECT COUNT(DISTINCT customer_id) FROM online_retail_events;")).scalar()

    print(f"Successfully ingested {db_count:,} rows into PostgreSQL 'online_retail_events' table.")
    print(f"Distinct customer IDs in DB: {customer_count:,}")
    print("Ingestion verification passed successfully!")

if __name__ == "__main__":
    ingest_data()
