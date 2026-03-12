import pandas as pd
import numpy as np
from faker import Faker
import random
import os
from datetime import datetime, timedelta

def generate_mock_data():
    fake = Faker()
    Faker.seed(42)
    np.random.seed(42)
    random.seed(42)

    os.makedirs('data/raw', exist_ok=True)

    # 1. products.csv
    categories = ['Electronics', 'Clothing', 'Home', 'Toys', 'Books']
    products = []
    
    # 20 products
    for i in range(1, 21):
        product_name = fake.word().capitalize() + " " + fake.word().capitalize()
        category = random.choice(categories)
        unit_price = round(random.uniform(10.0, 500.0), 2)
        products.append({
            'product_id': f'P{i:03d}',
            'product_name': product_name,
            'category': category,
            'unit_price': unit_price
        })
    
    df_products = pd.DataFrame(products)
    df_products.to_csv('data/raw/products.csv', index=False)
    print("Created data/raw/products.csv")

    # 2. customers.csv
    # Requirements: duplicates, missing emails, malformed emails, leading/trailing spaces, missing region
    regions = ['North', 'South', 'East', 'West', None]  # None for missing region
    customers = []
    
    # Base 50 unique customers
    customer_ids = [f'C{i:03d}' for i in range(1, 51)]
    
    for cid in customer_ids:
        name = fake.name()
        # Add random spaces
        if random.random() < 0.2:
            name = f"  {name} "
            
        region = random.choice(regions)
        if region and random.random() < 0.2:
            region = f" {region}  "
            
        email = fake.email()
        if random.random() < 0.1:
            email = None # missing email
        elif random.random() < 0.1:
            # malformed email
            email = email.replace('@', '') if random.random() < 0.5 else email.replace('.', '')
            
        signup_date = fake.date_between(start_date='-3y', end_date='today')
        
        customers.append({
            'customer_id': cid,
            'name': name,
            'email': email,
            'region': region,
            'signup_date': signup_date.strftime('%Y-%m-%d')
        })
        
        # Inject realistic duplicates based on requirements (keep most recent signup)
        if random.random() < 0.15: # 15% duplicate chance
            dup = customers[-1].copy()
            # Duplicate has an older signup date usually
            older_date = signup_date - timedelta(days=random.randint(10, 100))
            dup['signup_date'] = older_date.strftime('%Y-%m-%d')
            customers.append(dup)

    # Add unparseable dates
    if customers:
         customers[0]['signup_date'] = 'invalid-date'

    df_customers = pd.DataFrame(customers)
    # Shuffle slightly
    df_customers = df_customers.sample(frac=1).reset_index(drop=True)
    df_customers.to_csv('data/raw/customers.csv', index=False)
    print(f"Created data/raw/customers.csv with {len(df_customers)} rows.")

    # 3. orders.csv
    # Requirements: mixed dates, missing amounts, null cid/oid, unparseable status
    statuses = ['completed', 'pending', 'cancelled', 'refunded', 'done', 'canceled', 'Unknown']
    orders = []
    
    product_names = df_products['product_name'].tolist()
    # add some products not in products.csv
    product_names.append('Ghost Item A') 
    
    date_formats = ['%Y-%m-%d', '%d/%m/%Y', '%m-%d-%Y']

    for i in range(1, 201):
        order_id = f'O{i:04d}'
        customer_id = random.choice(customer_ids)
        product = random.choice(product_names)
        
        # 10% chance amount is missing
        if random.random() < 0.1:
            amount = None
        else:
            # Look up price and multiply by random qty
            try:
                price = df_products[df_products['product_name'] == product]['unit_price'].values[0]
            except IndexError:
                price = 25.0
            amount = round(price * random.randint(1, 5), 2)
            
        raw_date = fake.date_between(start_date='-1y', end_date='today')
        fmt = random.choice(date_formats)
        order_date = raw_date.strftime(fmt)
        
        status = random.choice(statuses)
        
        # 5% chance both cid and oid are null
        if random.random() < 0.05:
            order_id = None
            customer_id = None
            
        orders.append({
            'order_id': order_id,
            'customer_id': customer_id,
            'product': product,
            'amount': amount,
            'order_date': order_date,
            'status': status
        })

    df_orders = pd.DataFrame(orders)
    df_orders.to_csv('data/raw/orders.csv', index=False)
    print(f"Created data/raw/orders.csv with {len(df_orders)} rows.")

if __name__ == "__main__":
    generate_mock_data()
