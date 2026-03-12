import pytest
import pandas as pd
import numpy as np
import sys
import os

# Add parent directory to path to import clean_data
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from clean_data import clean_customers, clean_orders

def test_clean_customers_email_validation():
    df = pd.DataFrame({
        'customer_id': ['C001', 'C002', 'C003'],
        'signup_date': ['2023-01-01', '2023-01-02', '2023-01-03'],
        'email': ['valid@example.com', 'invalidemail.com', None],
        'name': ['Alice', 'Bob', 'Charlie'],
        'region': ['North', 'South', 'East']
    })
    
    cleaned, report = clean_customers(df)
    
    assert cleaned.loc[cleaned['customer_id'] == 'C001', 'is_valid_email'].values[0] == True
    assert cleaned.loc[cleaned['customer_id'] == 'C002', 'is_valid_email'].values[0] == False
    assert cleaned.loc[cleaned['customer_id'] == 'C003', 'is_valid_email'].values[0] == False

def test_clean_orders_date_parsing_and_status():
    df = pd.DataFrame({
        'order_id': ['O1', 'O2', 'O3'],
        'customer_id': ['C1', 'C2', 'C3'],
        'order_date': ['2023-01-15', '15/01/2023', '01-15-2023'],
        'amount': [10.0, 20.0, 30.0],
        'product': ['P1', 'P2', 'P3'],
        'status': ['completed', 'pending', 'done']
    })
    
    cleaned, report = clean_orders(df)
    
    # Check date normalization
    assert all(cleaned['order_date'] == '2023-01-15')
    
    # Check status normalization ('done' -> 'completed')
    assert cleaned.loc[cleaned['order_id'] == 'O3', 'status'].values[0] == 'completed'

def test_clean_customers_deduplication():
    df = pd.DataFrame({
        'customer_id': ['C001', 'C001'],
        'signup_date': ['2023-01-01', '2023-02-01'],
        'email': ['alice@test.com', 'alice@test.com'],
        'name': ['Alice', 'Alice '],
        'region': ['North', 'North']
    })
    
    cleaned, report = clean_customers(df)
    
    # Should only keep 1, the most recent one ('2023-02-01')
    assert len(cleaned) == 1
    assert cleaned['signup_date'].values[0] == '2023-02-01'
    # Whitespace stripping from name
    assert cleaned['name'].values[0] == 'Alice'
