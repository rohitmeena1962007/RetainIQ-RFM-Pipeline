import os
import zipfile
import requests
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
RAW_CSV_PATH = os.path.join(DATA_DIR, "raw_online_retail.csv")
UCI_ZIP_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
FALLBACK_URLS = [
    "https://raw.githubusercontent.com/datasets/online-retail-ii/main/data/online_retail_ii.csv",
    "https://raw.githubusercontent.com/guipsamora/pandas_exercises/master/07_Visualization/Online_Retail/Online_Retail.csv"
]

def download_dataset():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(RAW_CSV_PATH) and os.path.getsize(RAW_CSV_PATH) > 1000:
        print(f"Raw dataset already exists at {RAW_CSV_PATH}")
        return

    print("Downloading Online Retail II dataset from UCI Machine Learning Repository...")
    try:
        response = requests.get(UCI_ZIP_URL, timeout=60)
        response.raise_for_status()
        zip_path = os.path.join(DATA_DIR, "online_retail_ii.zip")
        with open(zip_path, "wb") as f:
            f.write(response.content)

        print("Extracting zip contents...")
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(DATA_DIR)

        # Look for Excel file or CSV file in extracted contents
        extracted_files = os.listdir(DATA_DIR)
        excel_file = None
        for f in extracted_files:
            if f.endswith(".xlsx") or f.endswith(".xls"):
                excel_file = os.path.join(DATA_DIR, f)
                break

        if excel_file:
            print(f"Reading Excel sheets from {excel_file}...")
            xl = pd.ExcelFile(excel_file)
            sheet_dfs = []
            for sheet_name in xl.sheet_names:
                print(f"Reading sheet: {sheet_name}")
                df_sheet = xl.parse(sheet_name)
                sheet_dfs.append(df_sheet)
            combined_df = pd.concat(sheet_dfs, ignore_index=True)
            combined_df.to_csv(RAW_CSV_PATH, index=False)
            print(f"Successfully saved combined raw dataset to {RAW_CSV_PATH} ({len(combined_df)} rows).")
            return

    except Exception as e:
        print(f"Failed to fetch from UCI directly ({e}). Trying fallback sources...")

    # Fallback to direct CSV mirrors if zip extraction fails
    for url in FALLBACK_URLS:
        try:
            print(f"Fetching fallback dataset from {url}...")
            df = pd.read_csv(url, encoding="ISO-8859-1")
            df.to_csv(RAW_CSV_PATH, index=False)
            print(f"Successfully saved raw dataset to {RAW_CSV_PATH} ({len(df)} rows).")
            return
        except Exception as fallback_err:
            print(f"Fallback {url} failed: {fallback_err}")

    raise RuntimeError("Could not download raw dataset from any source.")

if __name__ == "__main__":
    download_dataset()
