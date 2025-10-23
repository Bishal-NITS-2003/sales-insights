# generate_data.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


np.random.seed(42)
random.seed(42)


# settings
n_products = 800
n_sellers = 120
n_users = 15000
n_orders = 60000
start_date = datetime.now() - timedelta(days=720)


# products
categories = ['Mobiles','Electronics','Home','Fashion','Beauty','Grocery']
products = []
for i in range(n_products):
    cat = np.random.choice(categories, p=[0.18,0.12,0.18,0.2,0.12,0.2])
    mrp = int(np.random.lognormal(mean=6, sigma=1))
    products.append({'product_id':f'P{i:04d}','product_name':f'{cat}_Product_{i}','category':cat,'brand':f'Brand_{np.random.randint(1,80)}','mrp':mrp,'weight_g':int(np.random.uniform(50,2000))})
products = pd.DataFrame(products)
products.to_csv('data/products.csv', index=False)


# sellers
sellers = []
for i in range(n_sellers):
    sellers.append({'seller_id':f'S{i:03d}','seller_name':f'Seller_{i}','join_date':(start_date - timedelta(days=np.random.randint(30,2000))).strftime('%Y-%m-%d'),'rating':round(np.random.uniform(3.2,4.9),2)})
sellers = pd.DataFrame(sellers)
sellers.to_csv('data/sellers.csv', index=False)


# orders
orders = []
for i in range(n_orders):
    order_time = start_date + timedelta(days=np.random.randint(0,720), hours=np.random.randint(0,24), minutes=np.random.randint(0,60))
    pid = products.sample(1).iloc[0]
    sid = sellers.sample(1).iloc[0]
    quantity = np.random.choice([1,1,1,2,3], p=[0.7,0.1,0.1,0.08,0.02])
    price = max(1, int(pid['mrp'] * np.random.uniform(0.6,1.0)))
    discount = round((1 - price/pid['mrp'])*100,2)
    is_returned = np.random.choice([0,1], p=[0.92,0.08])
    delivery_time = int(np.random.choice([2,3,4,5,7,10], p=[0.25,0.25,0.2,0.15,0.1,0.05]))
    orders.append({'order_id':f'O{i:06d}','user_id':f'U{np.random.randint(1,n_users):05d}','product_id':pid['product_id'],'seller_id':sid['seller_id'],'order_timestamp':order_time.strftime('%Y-%m-%d %H:%M:%S'),'quantity':quantity,'price':price,'discount_pct':discount,'category':pid['category'],'payment_method':np.random.choice(['card','cod','upi','wallet'], p=[0.45,0.3,0.2,0.05]),'device_type':np.random.choice(['mobile','desktop','app'], p=[0.7,0.15,0.15]),'is_returned':is_returned,'delivery_time_days':delivery_time})


orders = pd.DataFrame(orders)
orders.to_csv('data/orders.csv', index=False)
print('Data generated: data/products.csv, data/sellers.csv, data/orders.csv')