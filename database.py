import sqlite3
import os

DB_PATH = "chaiwala.db"

def get_connection():
    """Get database connection with row factory"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON")
    
    return conn

def init_database():
    """Initialize database (run this once)"""
    from models import create_tables, seed_default_menu
    
    print("📦 Setting up database...")
    create_tables()
    print("✅ Tables created/updated successfully!")
    
    seed_default_menu()
    print("✅ Default menu seeded successfully!")

if __name__ == "__main__":
    init_database()