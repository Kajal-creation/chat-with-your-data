"""Generates sample_sales.csv (superstore-style data). Run: python make_sample_data.py"""
import csv
import random
from datetime import date, timedelta

random.seed(42)
cities = ["Pune", "Mumbai", "Nashik", "Delhi", "Gurgaon", "Bengaluru", "Hyderabad", "Chennai"]
catalog = {
    "Technology": [("Laptop", 55000), ("Smartphone", 22000), ("Headphones", 3000), ("Monitor", 12000)],
    "Furniture": [("Office Chair", 7000), ("Desk", 12000), ("Bookshelf", 6000)],
    "Office Supplies": [("Notebook", 150), ("Printer Paper", 450), ("Pen Set", 250), ("Stapler", 300)],
}
margin = {"Technology": (0.05, 0.25), "Furniture": (-0.10, 0.20), "Office Supplies": (0.10, 0.35)}

start = date(2024, 1, 1)
rows = []
for _ in range(1500):
    d = start + timedelta(days=random.randint(0, 3 * 365 - 1))
    cat = random.choice(list(catalog))
    product, price = random.choice(catalog[cat])
    qty = random.randint(1, 5)
    sales = round(price * qty * random.uniform(0.9, 1.0), 2)
    profit = round(sales * random.uniform(*margin[cat]), 2)
    rows.append([d.isoformat(), random.choice(cities), cat, product, qty, sales, profit])

with open("sample_sales.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["order_date", "city", "category", "product", "quantity", "sales", "profit"])
    w.writerows(sorted(rows))
print("Created sample_sales.csv with", len(rows), "rows")
