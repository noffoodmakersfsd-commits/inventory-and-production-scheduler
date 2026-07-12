import sqlite3
import pandas as pd

def get_connection():
    """Local SQLite Database Connection - Sync-ready for Google Drive Backup"""
    try:
        conn = sqlite3.connect("factory_backup.db")
        conn.row_factory = sqlite3.Row  # Dict-like behavior support ke liye
        return conn
    except Exception as e:
        print(f"❌ Database Connection Error: {e}")
        return None

def init_db():
    """Tables initialization schema for SQLite"""
    conn = get_connection()
    if not conn:
        return
    cursor = conn.cursor()
    
    # 1. Inventory Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT UNIQUE,
            packing TEXT,
            category TEXT,
            unit TEXT,
            safety_stock INTEGER,
            current_stock INTEGER DEFAULT 0
        );
    """)
    
    # 2. Customers Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT UNIQUE,
            phone TEXT,
            email TEXT DEFAULT 'N/A',
            address TEXT
        );
    """)
    
    # 3. Orders Table (Unified architecture for simplicity and performance)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            item_name TEXT,
            qty_ordered INTEGER DEFAULT 0,
            qty_to_produce INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Pending Production',
            order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    conn.commit()
    cursor.close()
    conn.close()

# Automatic boot activation
init_db()

# --- INVENTORY ACTIONS (CRUD) ---
def fetch_all_inventory():
    conn = get_connection()
    if not conn: return []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM inventory ORDER BY item_name ASC;")
    rows = cursor.fetchall()
    data = [dict(row) for row in rows]
    cursor.close()
    conn.close()
    return data

def insert_inventory(item_name, packing, category, unit, safety_stock, current_stock=0):
    conn = get_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO inventory (item_name, packing, category, unit, safety_stock, current_stock) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(item_name) DO UPDATE SET packing=excluded.packing, category=excluded.category, safety_stock=excluded.safety_stock;",
            (item_name, packing, category, unit, safety_stock, current_stock)
        )
        conn.commit()
        cursor.close()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def update_inventory_item(item_id, item_name, packing, category, unit, safety_stock, current_stock):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE inventory 
        SET item_name=?, packing=?, category=?, unit=?, safety_stock=?, current_stock=? 
        WHERE id=?;
    """, (item_name, packing, category, unit, safety_stock, current_stock, item_id))
    conn.commit()
    cursor.close()
    conn.close()

def delete_inventory_item(item_id):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventory WHERE id=?;", (item_id,))
    conn.commit()
    cursor.close()
    conn.close()

def update_stock_level(item_name, new_stock):
    conn = get_connection()
    if not conn: return False
    cursor = conn.cursor()
    cursor.execute("UPDATE inventory SET current_stock = ? WHERE item_name = ?;", (new_stock, item_name))
    conn.commit()
    cursor.close()
    conn.close()
    return True

# --- CUSTOMER ACTIONS (CRUD) ---
def insert_customer(customer_name, phone, address, email='N/A'):
    conn = get_connection()
    if not conn: return False
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO customers (customer_name, phone, email, address) VALUES (?, ?, ?, ?);",
            (customer_name, phone, email, address)
        )
        conn.commit()
        cursor.close()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def fetch_all_customers():
    conn = get_connection()
    if not conn: return []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM customers ORDER BY customer_name ASC;")
    rows = cursor.fetchall()
    data = [dict(row) for row in rows]
    cursor.close()
    conn.close()
    return data

def update_customer_record(cust_id, name, phone, email, address):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE customers 
        SET customer_name=?, phone=?, email=?, address=? 
        WHERE id=?;
    """, (name, phone, email, address, cust_id))
    conn.commit()
    cursor.close()
    conn.close()

def delete_customer_record(cust_id):
    conn = get_connection()
    if not conn: return
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE id=?;", (cust_id,))
    conn.commit()
    cursor.close()
    conn.close()

# --- ORDERS & PRODUCTION ACTIONS ---
def insert_order(client_name, product_name, quantity, status='Pending Production'):
    conn = get_connection()
    if not conn: return None
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO orders (customer_name, item_name, qty_ordered, qty_to_produce, status) VALUES (?, ?, ?, ?, ?);",
        (client_name, product_name, quantity, quantity, status)
    )
    last_id = cursor.lastrowid
    conn.commit()
    cursor.close()
    conn.close()
    return last_id

def fetch_all_orders():
    """Grouped multi-item historical order query optimized using SQLite group_concat"""
    conn = get_connection()
    if not conn: return []
    cursor = conn.cursor()
    query = """
        SELECT 
            MIN(id) as id, 
            customer_name, 
            group_concat(item_name || ' (' || qty_ordered || ')', ', ') as combined_products,
            SUM(qty_ordered) as total_qty,
            status, 
            order_date 
        FROM orders 
        GROUP BY customer_name, order_date, status
        ORDER BY id DESC;
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    data = []
    for row in rows:
        data.append({
            'Order ID': row['id'],
            'Client Name': row['customer_name'],
            'Product Name': row['combined_products'],
            'Quantity Ordered': row['total_qty'],
            'Fulfillment Status': row['status'],
            'Date Created': row['order_date']
        })
    cursor.close()
    conn.close()
    return data

def fetch_pending_production():
    conn = get_connection()
    if not conn: return []
    cursor = conn.cursor()
    cursor.execute("SELECT id as schedule_id, item_name, qty_to_produce, status FROM orders WHERE status = 'Pending Production' ORDER BY id DESC;")
    rows = cursor.fetchall()
    data = [dict(row) for row in rows]
    cursor.close()
    conn.close()
    return data
