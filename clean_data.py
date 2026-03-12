import pandas as pd
import numpy as np
import logging
from pathlib import Path
import re

# Configure basic logging for warnings
logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')

def load_data(filepath):
    """Safely loads CSV data with error handling."""
    try:
        df = pd.read_csv(filepath)
        return df
    except FileNotFoundError:
        logging.error(f"File not found: {filepath}")
        raise
    except pd.errors.EmptyDataError:
        logging.error(f"File is empty: {filepath}")
        raise

def clean_customers(df):
    """
    Cleans the customers dataset.
    """
    initial_rows = len(df)
    initial_nulls = df.isnull().sum().to_dict()

    # Make a copy to avoid SettingWithCopyWarning
    df = df.copy()

    # 1. Parse signup_date to find most recent
    # Initial parsing to get actual datetime objects to sort properly
    def try_parse_date(x):
        try:
            return pd.to_datetime(x)
        except Exception:
            return pd.NaT

    df['parsed_date'] = df['signup_date'].apply(try_parse_date)
    
    # Log unparseable dates
    unparseable = df['parsed_date'].isna() & df['signup_date'].notna()
    if unparseable.any():
        logging.warning(f"Found {unparseable.sum()} unparseable signup dates. Replacing with NaT.")

    # 2. Sort by parsed_date to keep most recent signup_date, then drop duplicates
    df = df.sort_values('parsed_date', na_position='first', ascending=True)
    df = df.drop_duplicates(subset=['customer_id'], keep='last')
    
    rows_after_dedup = len(df)
    duplicates_removed = initial_rows - rows_after_dedup

    # Assign parsed date back as string YYYY-MM-DD
    df['signup_date'] = df['parsed_date'].dt.strftime('%Y-%m-%d')
    df = df.drop(columns=['parsed_date'])

    # 3. Standardize email & flag validity
    df['email'] = df['email'].astype(str).str.lower().str.strip()
    # Replace the pandas "nan" or "None" strings with actual missing values if needed
    df['email'] = df['email'].replace({'nan': np.nan, 'none': np.nan})

    def is_valid(email):
        if pd.isna(email) or not isinstance(email, str):
            return False
        if '@' not in email or '.' not in email:
            return False
        return True

    df['is_valid_email'] = df['email'].apply(is_valid)

    # 4. Strip leading/trailing whitespace
    if 'name' in df.columns:
        df['name'] = df['name'].astype(str).str.strip()
    if 'region' in df.columns:
        df['region'] = df['region'].astype(str).str.strip()
        # pandas sometimes keeps NaN as string "nan" after astype(str). Handle it:
        df['region'] = df['region'].replace({'nan': np.nan, 'None': np.nan})

    # 5. Fill missing region
    if 'region' in df.columns:
        df['region'] = df['region'].fillna('Unknown')

    final_nulls = df.isnull().sum().to_dict()

    return df, {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "duplicates_removed": duplicates_removed,
        "initial_nulls": initial_nulls,
        "final_nulls": final_nulls
    }

def clean_orders(df):
    """
    Cleans the orders dataset.
    """
    initial_rows = len(df)
    initial_nulls = df.isnull().sum().to_dict()

    df = df.copy()

    # 1. Drop rows where both customer_id and order_id are null
    df = df.dropna(subset=['customer_id', 'order_id'], how='all')
    rows_after_drops = len(df)

    # 2. Parse order_date
    def parse_date(val):
        if pd.isna(val):
            return pd.NaT
        for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%m-%d-%Y'):
            try: 
                return pd.to_datetime(val, format=fmt)
            except Exception: 
                pass
        return pd.NaT

    df['order_date_dt'] = df['order_date'].apply(parse_date)
    # 3. Add order_year_month (YYYY-MM)
    df['order_year_month'] = df['order_date_dt'].dt.strftime('%Y-%m')
    df['order_date'] = df['order_date_dt'].dt.strftime('%Y-%m-%d')
    df = df.drop(columns=['order_date_dt'])

    # 4. Fill missing amount with median grouped by product
    df['amount'] = df['amount'].fillna(df.groupby('product')['amount'].transform('median'))

    # 5. Normalize status column
    status_map = {
        'done': 'completed',
        'canceled': 'cancelled'
    }
    if 'status' in df.columns:
        df['status'] = df['status'].astype(str).str.lower().str.strip()
        df['status'] = df['status'].replace(status_map)
        
        valid_statuses = {'completed', 'pending', 'cancelled', 'refunded'}
        df.loc[~df['status'].isin(valid_statuses), 'status'] = 'Unknown'

    final_nulls = df.isnull().sum().to_dict()

    return df, {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "unrecoverable_dropped": initial_rows - rows_after_drops,
        "initial_nulls": initial_nulls,
        "final_nulls": final_nulls
    }

def main():
    BASE_DIR = Path(__file__).parent
    RAW_DIR = BASE_DIR / 'data' / 'raw'
    PROCESSED_DIR = BASE_DIR / 'data' / 'processed'

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("--- Starting Data Cleaning ---")
    
    # 1. Clean Customers
    customers_path = RAW_DIR / 'customers.csv'
    df_customers_raw = load_data(customers_path)
    df_customers_clean, cust_report = clean_customers(df_customers_raw)
    df_customers_clean.to_csv(PROCESSED_DIR / 'customers_clean.csv', index=False)
    
    print("\n[Customers Report]")
    print(f"Rows Before: {cust_report['initial_rows']}, After: {cust_report['final_rows']}")
    print(f"Duplicates Removed: {cust_report['duplicates_removed']}")
    print("Nulls Before:")
    for k, v in cust_report['initial_nulls'].items(): print(f"  {k}: {v}")
    print("Nulls After:")
    for k, v in cust_report['final_nulls'].items(): print(f"  {k}: {v}")

    # 2. Clean Orders
    orders_path = RAW_DIR / 'orders.csv'
    df_orders_raw = load_data(orders_path)
    df_orders_clean, ord_report = clean_orders(df_orders_raw)
    df_orders_clean.to_csv(PROCESSED_DIR / 'orders_clean.csv', index=False)
    
    print("\n[Orders Report]")
    print(f"Rows Before: {ord_report['initial_rows']}, After: {ord_report['final_rows']}")
    print(f"Unrecoverable rows dropped: {ord_report['unrecoverable_dropped']}")
    print("Nulls Before:")
    for k, v in ord_report['initial_nulls'].items(): print(f"  {k}: {v}")
    print("Nulls After:")
    for k, v in ord_report['final_nulls'].items(): print(f"  {k}: {v}")

    print("\nData cleaning finished successfully.")

if __name__ == "__main__":
    main()
