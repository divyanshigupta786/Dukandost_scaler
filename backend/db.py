import sqlite3
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from backend.config import settings

def get_connection():
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Shops table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS shops (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        owner_name TEXT NOT NULL,
        phone TEXT,
        preferred_language TEXT DEFAULT 'hi',
        currency TEXT DEFAULT 'INR',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );
    """)
    
    # 2. Customers table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id TEXT PRIMARY KEY,
        shop_id TEXT NOT NULL,
        name TEXT NOT NULL,
        phone TEXT,
        total_credit_given REAL DEFAULT 0.0,
        total_repaid REAL DEFAULT 0.0,
        current_balance REAL DEFAULT 0.0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY(shop_id) REFERENCES shops(id)
    );
    """)
    
    # 3. Products table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id TEXT PRIMARY KEY,
        shop_id TEXT NOT NULL,
        name TEXT NOT NULL,
        category TEXT,
        unit TEXT DEFAULT 'packet',
        purchase_price REAL DEFAULT 0.0,
        selling_price REAL DEFAULT 0.0,
        stock_quantity REAL DEFAULT 0.0,
        min_stock_threshold REAL DEFAULT 5.0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY(shop_id) REFERENCES shops(id)
    );
    """)
    
    # 4. Transactions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        shop_id TEXT NOT NULL,
        type TEXT NOT NULL,
        amount REAL NOT NULL,
        description TEXT,
        customer_id TEXT,
        customer_name TEXT,
        product_id TEXT,
        product_name TEXT,
        quantity REAL,
        raw_voice_text TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(shop_id) REFERENCES shops(id)
    );
    """)
    
    # 5. Customer Ledger
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customer_ledger (
        id TEXT PRIMARY KEY,
        shop_id TEXT NOT NULL,
        customer_id TEXT NOT NULL,
        transaction_id TEXT,
        entry_type TEXT NOT NULL,
        amount REAL NOT NULL,
        balance_after REAL NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(shop_id) REFERENCES shops(id),
        FOREIGN KEY(customer_id) REFERENCES customers(id)
    );
    """)
    
    # 6. Inventory Movements
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS inventory_movements (
        id TEXT PRIMARY KEY,
        shop_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        movement_type TEXT NOT NULL,
        quantity REAL NOT NULL,
        quantity_after REAL NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY(shop_id) REFERENCES shops(id),
        FOREIGN KEY(product_id) REFERENCES products(id)
    );
    """)
    
    conn.commit()
    conn.close()

def seed_demo_data(shop_id: str = "shop_kirana_001"):
    conn = get_connection()
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    
    # Ensure shop exists
    cursor.execute("SELECT id FROM shops WHERE id = ?", (shop_id,))
    if not cursor.fetchone():
        cursor.execute("""
        INSERT INTO shops (id, name, owner_name, phone, preferred_language, currency, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (shop_id, "Sharma Kirana & General Store", "Radheshyam Sharma", "9876543210", "hi", "INR", now, now))
    
    # Seed Customers if empty
    cursor.execute("SELECT COUNT(*) as cnt FROM customers WHERE shop_id = ?", (shop_id,))
    if cursor.fetchone()["cnt"] == 0:
        customers = [
            (f"cust_1_{shop_id}", shop_id, "Ramesh", "9811122233", 800.0, 300.0, 500.0, now, now),
            (f"cust_2_{shop_id}", shop_id, "Amit", "9822233344", 450.0, 450.0, 0.0, now, now),
            (f"cust_3_{shop_id}", shop_id, "Priya", "9833344455", 1200.0, 200.0, 1000.0, now, now),
            (f"cust_4_{shop_id}", shop_id, "Suresh", "9844455566", 250.0, 0.0, 250.0, now, now)
        ]
        cursor.executemany("""
        INSERT INTO customers (id, shop_id, name, phone, total_credit_given, total_repaid, current_balance, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, customers)
        
        # Initial ledger entry for Ramesh
        cursor.execute("""
        INSERT INTO customer_ledger (id, shop_id, customer_id, transaction_id, entry_type, amount, balance_after, note, created_at)
        VALUES (?, ?, ?, ?, 'credit_given', ?, ?, ?, ?)
        """, (str(uuid.uuid4()), shop_id, f"cust_1_{shop_id}", None, 500.0, 500.0, "Initial Udhaar Balance", now))
    
    # Seed Products if empty
    cursor.execute("SELECT COUNT(*) as cnt FROM products WHERE shop_id = ?", (shop_id,))
    if cursor.fetchone()["cnt"] == 0:
        products = [
            (f"prod_1_{shop_id}", shop_id, "Doodh (Milk)", "Dairy", "litre", 55.0, 66.0, 25.0, 10.0, now, now),
            (f"prod_2_{shop_id}", shop_id, "Maggi", "Snacks", "packet", 12.0, 14.0, 8.0, 15.0, now, now), # Low stock!
            (f"prod_3_{shop_id}", shop_id, "Bread", "Bakery", "packet", 35.0, 45.0, 4.0, 10.0, now, now), # Low stock!
            (f"prod_4_{shop_id}", shop_id, "Basmati Rice", "Grains", "kg", 80.0, 105.0, 50.0, 15.0, now, now),
            (f"prod_5_{shop_id}", shop_id, "Aashirvaad Atta 5kg", "Grains", "packet", 210.0, 245.0, 18.0, 5.0, now, now),
            (f"prod_6_{shop_id}", shop_id, "Tata Salt", "Groceries", "packet", 22.0, 28.0, 30.0, 10.0, now, now),
            (f"prod_7_{shop_id}", shop_id, "Fortune Oil 1L", "Oil", "litre", 130.0, 155.0, 12.0, 10.0, now, now)
        ]
        cursor.executemany("""
        INSERT INTO products (id, shop_id, name, category, unit, purchase_price, selling_price, stock_quantity, min_stock_threshold, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, products)
    
    # Seed initial transactions if empty
    cursor.execute("SELECT COUNT(*) as cnt FROM transactions WHERE shop_id = ?", (shop_id,))
    if cursor.fetchone()["cnt"] == 0:
        transactions = [
            (str(uuid.uuid4()), shop_id, "sale", 1500.0, "Subah ki bikri (Morning grocery sale)", None, None, None, None, None, "Subah 1500 ki sale hui", now),
            (str(uuid.uuid4()), shop_id, "expense", 450.0, "Doodh procurement (Milk vendor payment)", None, None, None, None, None, "Doodh wale ko 450 diye", now),
            (str(uuid.uuid4()), shop_id, "credit_given", 500.0, "Ramesh udhaar purchase", "cust_1", "Ramesh", None, None, None, "Ramesh ne 500 udhaar liya", now)
        ]
        cursor.executemany("""
        INSERT INTO transactions (id, shop_id, type, amount, description, customer_id, customer_name, product_id, product_name, quantity, raw_voice_text, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, transactions)

    conn.commit()
    conn.close()

def reset_database(shop_id: str = "shop_kirana_001"):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory_movements WHERE shop_id = ?", (shop_id,))
    cursor.execute("DELETE FROM customer_ledger WHERE shop_id = ?", (shop_id,))
    cursor.execute("DELETE FROM transactions WHERE shop_id = ?", (shop_id,))
    cursor.execute("DELETE FROM products WHERE shop_id = ?", (shop_id,))
    cursor.execute("DELETE FROM customers WHERE shop_id = ?", (shop_id,))
    cursor.execute("DELETE FROM shops WHERE id = ?", (shop_id,))
    conn.commit()
    conn.close()
    seed_demo_data(shop_id)
