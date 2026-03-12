import pandas as pd
import argparse
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def load_dataset(filepath):
    try:
        return pd.read_csv(filepath)
    except FileNotFoundError:
        logging.error(f"File not found: {filepath}")
        raise
    except pd.errors.EmptyDataError:
        logging.error(f"Data file is empty: {filepath}")
        raise

def perform_analysis(config):
    # 1. Load data
    logging.info("Loading datasets...")
    customers = load_dataset(config['customers_path'])
    orders = load_dataset(config['orders_path'])
    products = load_dataset(config['products_path'])

    # 2. Merging
    logging.info("Merging datasets...")
    orders_with_customers = pd.merge(orders, customers, on='customer_id', how='left')
    full_data = pd.merge(orders_with_customers, products, left_on='product', right_on='product_name', how='left')

    # Reporting un-matched rows
    no_customer = full_data['name'].isna().sum()
    no_product = full_data['product_id'].isna().sum()
    
    logging.info(f"Report: {no_customer} order rows have no matching customer.")
    logging.info(f"Report: {no_product} order rows have no matching product.")

    output_dir = Path(config['output_dir'])
    output_dir.mkdir(parents=True, exist_ok=True)

    # Base completed orders
    completed_orders = full_data[full_data['status'] == 'completed'].copy()
    completed_orders['order_date'] = pd.to_datetime(completed_orders['order_date'])

    # 3. Monthly Revenue Trend
    logging.info("Computing Monthly Revenue Trend...")
    monthly_revenue = completed_orders.groupby('order_year_month')['amount'].sum().reset_index()
    monthly_revenue = monthly_revenue.rename(columns={'amount': 'total_revenue'})
    monthly_revenue.to_csv(output_dir / 'monthly_revenue.csv', index=False)

    # 4. Top Customers & Churn Indicator
    logging.info("Computing Top Customers and Churn...")
    
    # Total spend per customer
    customer_spend = completed_orders.groupby(['customer_id', 'name', 'region'])['amount'].sum().reset_index()
    customer_spend = customer_spend.rename(columns={'amount': 'total_spend'})
    
    # Top 10 by spend
    top_customers = customer_spend.sort_values('total_spend', ascending=False).head(10)
    
    # Churn calculation: maximum date in entire set
    max_date = pd.to_datetime(full_data['order_date']).max()
    
    # Latest order date per customer (completed only)
    latest_orders = completed_orders.groupby('customer_id')['order_date'].max().reset_index()
    latest_orders['days_since_last_order'] = (max_date - latest_orders['order_date']).dt.days
    latest_orders['churned'] = latest_orders['days_since_last_order'] > 90
    
    # Also customers with 0 completed orders are churned (left join will impute NaN)
    # But since top_customers only includes those with completed orders, we just merge
    top_customers = pd.merge(top_customers, latest_orders[['customer_id', 'churned']], on='customer_id', how='left')
    top_customers['churned'] = top_customers['churned'].fillna(True)
    
    top_customers.to_csv(output_dir / 'top_customers.csv', index=False)

    # 5. Category Performance
    logging.info("Computing Category Performance...")
    # Using all orders (or completed only? typically completed only for revenue)
    # The requirement says "total revenue, average order value, and number of orders"
    cat_perf = completed_orders.groupby('category').agg(
        total_revenue=('amount', 'sum'),
        average_order_value=('amount', 'mean'),
        number_of_orders=('order_id', 'count')
    ).reset_index()
    cat_perf.to_csv(output_dir / 'category_performance.csv', index=False)

    # 6. Regional Analysis
    logging.info("Computing Regional Analysis...")
    # Customers by region (using the unique customers table)
    # Total revenue by region (from completed orders)
    # Region might come from customer info.
    customer_counts = customers.groupby('region').size().reset_index(name='number_of_customers')
    
    reg_orders = completed_orders.groupby('region').agg(
        total_revenue=('amount', 'sum'),
        number_of_orders=('order_id', 'count')
    ).reset_index()
    
    regional_analysis = pd.merge(customer_counts, reg_orders, on='region', how='left')
    regional_analysis['total_revenue'] = regional_analysis['total_revenue'].fillna(0)
    regional_analysis['number_of_orders'] = regional_analysis['number_of_orders'].fillna(0)
    
    # avg revenue per customer
    regional_analysis['average_revenue_per_customer'] = (
        regional_analysis['total_revenue'] / regional_analysis['number_of_customers']
    ).fillna(0)
    
    regional_analysis.to_csv(output_dir / 'regional_analysis.csv', index=False)
    logging.info("Analysis complete. All outputs saved.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Analyze cleaned data.')
    parser.add_argument('--customers', default='data/processed/customers_clean.csv', help='Cleaned customers file')
    parser.add_argument('--orders', default='data/processed/orders_clean.csv', help='Cleaned orders file')
    parser.add_argument('--products', default='data/raw/products.csv', help='Raw products file')
    parser.add_argument('--output', default='data/processed/', help='Output directory')
    args = parser.parse_args()

    BASE_DIR = Path(__file__).parent
    
    config = {
        'customers_path': BASE_DIR / args.customers,
        'orders_path': BASE_DIR / args.orders,
        'products_path': BASE_DIR / args.products,
        'output_dir': BASE_DIR / args.output
    }
    
    perform_analysis(config)
