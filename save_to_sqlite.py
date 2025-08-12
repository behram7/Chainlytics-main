import csv
import sqlite3
from urllib.parse import urlparse, parse_qs
from datetime import datetime

CSV_FILE = 'outfitters_products.csv'
DB_FILE = 'outfitters_products.db'

def extract_variant(url):
    try:
        parsed = urlparse(url)
        qs = parse_qs(parsed.query)
        variant = qs.get('variant')
        if variant:
            return variant[0]
    except Exception:
        pass
    return None

def main():
    with open(CSV_FILE, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        products = []
        for row in reader:
            variant = extract_variant(row['url'])
            if not variant:
                continue
            products.append({
                'id': variant,
                'name': row['product_name'],
                'price': row['price'],
                'category': row['category'],
                'sub_category': row['subcategory'],
                'scraped_date': datetime.now().strftime('%Y-%m-%d')
            })

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id TEXT PRIMARY KEY,
            name TEXT,
            price REAL,
            category TEXT,
            sub_category TEXT,
            scraped_date TEXT
        )
    ''')
    for p in products:
        try:
            c.execute('''
                INSERT OR REPLACE INTO products (id, name, price, category, sub_category, scraped_date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                p['id'], p['name'], p['price'], p['category'], p['sub_category'], p['scraped_date']
            ))
        except Exception as e:
            print(f"Failed to insert product {p['id']}: {e}")
    conn.commit()
    conn.close()
    print(f"Saved {len(products)} products to {DB_FILE}")

if __name__ == '__main__':
    main() 