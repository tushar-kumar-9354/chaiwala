#!/usr/bin/env python3
"""
Database Migration Script
Run this to update your existing database schema
"""

import sqlite3
from database import get_connection

def migrate_database():
    """Add missing columns to existing database"""
    print("🔄 Starting database migration...")
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check menu table columns
    cursor.execute("PRAGMA table_info(menu)")
    columns = cursor.fetchall()
    column_names = [col['name'] for col in columns]
    
    print(f"📊 Current menu columns: {column_names}")
    
    # Add missing columns to menu table
    if 'description' not in column_names:
        print("➕ Adding description column to menu...")
        cursor.execute("ALTER TABLE menu ADD COLUMN description TEXT")
    
    if 'category' not in column_names:
        print("➕ Adding category column to menu...")
        cursor.execute("ALTER TABLE menu ADD COLUMN category TEXT DEFAULT 'chai'")
    
    if 'available' not in column_names:
        print("➕ Adding available column to menu...")
        cursor.execute("ALTER TABLE menu ADD COLUMN available BOOLEAN DEFAULT 1")
    
    if 'created_at' not in column_names:
        print("➕ Adding created_at column to menu...")
        cursor.execute("ALTER TABLE menu ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    
    # Check orders table columns
    cursor.execute("PRAGMA table_info(orders)")
    columns = cursor.fetchall()
    column_names = [col['name'] for col in columns]
    
    print(f"📊 Current orders columns: {column_names}")
    
    # Add missing columns to orders table
    if 'total' not in column_names:
        print("➕ Adding total column to orders...")
        cursor.execute("ALTER TABLE orders ADD COLUMN total INTEGER DEFAULT 0")
    
    if 'special_instructions' not in column_names:
        print("➕ Adding special_instructions column to orders...")
        cursor.execute("ALTER TABLE orders ADD COLUMN special_instructions TEXT")
    
    if 'updated_at' not in column_names:
        print("➕ Adding updated_at column to orders...")
        cursor.execute("ALTER TABLE orders ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    
    # Create trigger
    try:
        print("🔄 Creating update trigger...")
        cursor.execute("DROP TRIGGER IF EXISTS update_orders_timestamp")
        cursor.execute("""
        CREATE TRIGGER update_orders_timestamp 
        AFTER UPDATE ON orders
        BEGIN
            UPDATE orders SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
        END;
        """)
    except Exception as e:
        print(f"⚠️ Trigger error: {e}")
    
    conn.commit()
    conn.close()
    
    print("✅ Migration completed successfully!")

if __name__ == "__main__":
    migrate_database()