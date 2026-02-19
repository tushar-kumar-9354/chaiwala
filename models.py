from database import get_connection

def create_tables():
    """Create database tables if they don't exist"""
    conn = get_connection()
    cursor = conn.cursor()

    # Check if menu table exists and get its columns
    cursor.execute("PRAGMA table_info(menu)")
    columns = cursor.fetchall()
    column_names = [col['name'] for col in columns]
    
    # If table doesn't exist, create it with all columns
    if not columns:
        cursor.execute("""
        CREATE TABLE menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            price INTEGER NOT NULL,
            description TEXT,
            category TEXT DEFAULT 'chai',
            available BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
    else:
        # Add missing columns if they don't exist
        if 'description' not in column_names:
            cursor.execute("ALTER TABLE menu ADD COLUMN description TEXT")
        if 'category' not in column_names:
            cursor.execute("ALTER TABLE menu ADD COLUMN category TEXT DEFAULT 'chai'")
        if 'available' not in column_names:
            cursor.execute("ALTER TABLE menu ADD COLUMN available BOOLEAN DEFAULT 1")
        if 'created_at' not in column_names:
            cursor.execute("ALTER TABLE menu ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

    # Check if orders table exists
    cursor.execute("PRAGMA table_info(orders)")
    columns = cursor.fetchall()
    column_names = [col['name'] for col in columns]
    
    if not columns:
        cursor.execute("""
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            menu_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total INTEGER NOT NULL,
            status TEXT DEFAULT 'placed',
            special_instructions TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(menu_id) REFERENCES menu(id)
        )
        """)
    else:
        # Add missing columns to orders table
        if 'total' not in column_names:
            cursor.execute("ALTER TABLE orders ADD COLUMN total INTEGER DEFAULT 0")
        if 'special_instructions' not in column_names:
            cursor.execute("ALTER TABLE orders ADD COLUMN special_instructions TEXT")
        if 'updated_at' not in column_names:
            cursor.execute("ALTER TABLE orders ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")

    # Create trigger for updated_at (SQLite doesn't support IF NOT EXISTS for triggers)
    try:
        cursor.execute("""
        CREATE TRIGGER update_orders_timestamp 
        AFTER UPDATE ON orders
        BEGIN
            UPDATE orders SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
        END;
        """)
    except:
        # Trigger might already exist
        pass

    conn.commit()
    conn.close()

def seed_default_menu():
    """Add default menu items if menu is empty"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if menu has items
    cursor.execute("SELECT COUNT(*) as count FROM menu")
    count = cursor.fetchone()["count"]
    
    if count == 0:
        default_items = [
            ("Masala Chai", 15, "Traditional Indian spiced tea", "chai", 1),
            ("Ginger Chai", 20, "Tea with fresh ginger", "chai", 1),
            ("Elaichi Chai", 20, "Cardamom flavored tea", "chai", 1),
            ("Lemon Tea", 15, "Tea with lemon and honey", "chai", 1),
            ("Green Tea", 25, "Healthy green tea", "chai", 1),
            ("Samosa", 20, "Crispy stuffed pastry", "snack", 1),
            ("Biscuit", 5, "Parle-G biscuits", "snack", 1),
            ("Kachori", 25, "Spicy lentil pastry", "snack", 1),
        ]
        
        for item in default_items:
            try:
                cursor.execute("""
                    INSERT INTO menu (name, price, description, category, available)
                    VALUES (?, ?, ?, ?, ?)
                """, item)
            except:
                # If description column doesn't exist, insert without it
                cursor.execute("""
                    INSERT INTO menu (name, price, category, available)
                    VALUES (?, ?, ?, ?)
                """, (item[0], item[1], item[3], item[4]))
        
        conn.commit()
    
    conn.close()