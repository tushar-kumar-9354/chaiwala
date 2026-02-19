from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from typing import Optional
import sqlite3
from datetime import datetime

from database import get_connection
from models import create_tables, seed_default_menu
from schemas import MenuCreate, OrderCreate, OrderUpdate, OrderStatus

app = FastAPI(
    title="ChaiWala API",
    description="A modern chai ordering system with real-time tracking",
    version="2.0.0"
)

# Create tables and seed default menu on startup
create_tables()
seed_default_menu()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ---------------- HELPER FUNCTIONS ----------------
def calculate_total(menu_id: int, quantity: int) -> int:
    """Calculate total price for an order"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT price FROM menu WHERE id = ?", (menu_id,))
    price = cursor.fetchone()["price"]
    conn.close()
    return price * quantity

# ---------------- WEB PAGES ----------------
@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/track", response_class=HTMLResponse)
async def track_page(request: Request):
    return templates.TemplateResponse("track_order.html", {"request": request})

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})

# ---------------- API: MENU ----------------
@app.post("/api/menu", status_code=201)
def add_menu_item(menu: MenuCreate):
    """Add a new item to the menu"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO menu (name, price, description, category, available) VALUES (?, ?, ?, ?, ?)",
            (menu.name, menu.price, menu.description, menu.category, menu.available)
        )
        menu_id = cursor.lastrowid
        conn.commit()
        
        # Fetch the created item
        cursor.execute("SELECT * FROM menu WHERE id = ?", (menu_id,))
        new_item = dict(cursor.fetchone())
        conn.close()
        return {"message": "Menu item added successfully", "item": new_item}
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Menu item with this name already exists")

@app.get("/api/menu")
def get_menu(available_only: bool = False):
    """Get all menu items"""
    conn = get_connection()
    cursor = conn.cursor()
    
    if available_only:
        cursor.execute("SELECT * FROM menu WHERE available = 1 ORDER BY category, name")
    else:
        cursor.execute("SELECT * FROM menu ORDER BY category, name")
    
    menu = cursor.fetchall()
    conn.close()
    return {"menu": [dict(item) for item in menu]}

@app.get("/api/menu/{item_id}")
def get_menu_item(item_id: int):
    """Get a specific menu item"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM menu WHERE id = ?", (item_id,))
    item = cursor.fetchone()
    conn.close()
    
    if not item:
        raise HTTPException(status_code=404, detail="Menu item not found")
    
    return dict(item)

@app.put("/api/menu/{item_id}")
def update_menu_item(item_id: int, menu: MenuCreate):
    """Update a menu item"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE menu 
        SET name = ?, price = ?, description = ?, category = ?, available = ?
        WHERE id = ?
    """, (menu.name, menu.price, menu.description, menu.category, menu.available, item_id))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Menu item not found")
    
    conn.commit()
    
    # Fetch updated item
    cursor.execute("SELECT * FROM menu WHERE id = ?", (item_id,))
    updated_item = dict(cursor.fetchone())
    conn.close()
    
    return {"message": "Menu item updated successfully", "item": updated_item}

@app.delete("/api/menu/{item_id}")
def delete_menu_item(item_id: int):
    """Delete a menu item (or mark as unavailable)"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Soft delete - mark as unavailable
    cursor.execute("UPDATE menu SET available = 0 WHERE id = ?", (item_id,))
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Menu item not found")
    
    conn.commit()
    conn.close()
    return {"message": "Menu item removed successfully"}

# ---------------- API: ORDERS ----------------
@app.post("/api/orders", status_code=201)
def place_order(order: OrderCreate):
    """Place a new order"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Validate chai exists and is available
    cursor.execute(
        "SELECT id, price, name FROM menu WHERE name = ? AND available = 1",
        (order.chai_name,)
    )
    menu_item = cursor.fetchone()
    
    if not menu_item:
        conn.close()
        raise HTTPException(
            status_code=400, 
            detail=f"'{order.chai_name}' is not available. Please check our menu."
        )
    
    # Calculate total
    total = menu_item["price"] * order.quantity
    
    # Insert order
    cursor.execute("""
        INSERT INTO orders (menu_id, quantity, status, total, created_at, special_instructions)
        VALUES (?, ?, ?, ?, datetime('now'), ?)
    """, (menu_item["id"], order.quantity, OrderStatus.PLACED.value, total, order.special_instructions))
    
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return {
        "message": "✅ Order placed successfully!",
        "order_id": order_id,
        "total": total,
        "chai_name": menu_item["name"],
        "quantity": order.quantity,
        "estimated_time": "5-7 minutes"
    }

@app.get("/api/orders/{order_id}")
def get_order(order_id: int):
    """Get order details by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            orders.id,
            menu.name as chai_name,
            menu.price,
            orders.quantity,
            orders.total,
            orders.status,
            orders.created_at,
            orders.special_instructions
        FROM orders
        JOIN menu ON orders.menu_id = menu.id
        WHERE orders.id = ?
    """, (order_id,))
    
    order = cursor.fetchone()
    conn.close()
    
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return dict(order)

@app.put("/api/orders/{order_id}/status")
def update_order_status(order_id: int, data: OrderUpdate):
    """Update order status"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Validate status
    try:
        status_value = OrderStatus(data.status).value
    except ValueError:
        conn.close()
        valid_statuses = [s.value for s in OrderStatus]
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    cursor.execute(
        "UPDATE orders SET status = ? WHERE id = ?",
        (status_value, order_id)
    )
    
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")
    
    conn.commit()
    conn.close()
    
    return {"message": f"Order #{order_id} status updated to '{status_value}'"}

@app.get("/api/orders")
def get_all_orders(
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """Get all orders with optional filtering"""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT 
            orders.id,
            menu.name as chai_name,
            orders.quantity,
            orders.total,
            orders.status,
            orders.created_at,
            orders.special_instructions
        FROM orders
        JOIN menu ON orders.menu_id = menu.id
    """
    params = []
    
    if status:
        query += " WHERE orders.status = ?"
        params.append(status)
    
    query += " ORDER BY orders.id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    cursor.execute(query, params)
    orders = cursor.fetchall()
    
    # Get total count
    cursor.execute("SELECT COUNT(*) as count FROM orders" + (" WHERE status = ?" if status else ""), 
                   ([status] if status else []))
    total = cursor.fetchone()["count"]
    
    conn.close()
    
    return {
        "orders": [dict(order) for order in orders],
        "total": total,
        "limit": limit,
        "offset": offset
    }

@app.delete("/api/orders/{order_id}")
def cancel_order(order_id: int):
    """Cancel an order (only if status is 'placed')"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check current status
    cursor.execute("SELECT status FROM orders WHERE id = ?", (order_id,))
    order = cursor.fetchone()
    
    if not order:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["status"] != OrderStatus.PLACED.value:
        conn.close()
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot cancel order with status '{order['status']}'. Only 'placed' orders can be cancelled."
        )
    
    cursor.execute("UPDATE orders SET status = ? WHERE id = ?", 
                   (OrderStatus.CANCELLED.value, order_id))
    conn.commit()
    conn.close()
    
    return {"message": f"Order #{order_id} has been cancelled"}

# ---------------- API: STATISTICS ----------------
@app.get("/api/stats")
def get_statistics():
    """Get order statistics"""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Today's date
    cursor.execute("""
        SELECT 
            COUNT(*) as total_orders,
            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
            SUM(CASE WHEN status = 'placed' THEN 1 ELSE 0 END) as pending,
            SUM(CASE WHEN status = 'preparing' THEN 1 ELSE 0 END) as preparing,
            SUM(total) as revenue
        FROM orders
        WHERE date(created_at) = date('now')
    """)
    today = dict(cursor.fetchone())
    
    # Popular items
    cursor.execute("""
        SELECT 
            menu.name,
            COUNT(*) as order_count,
            SUM(orders.quantity) as total_sold
        FROM orders
        JOIN menu ON orders.menu_id = menu.id
        GROUP BY menu.id
        ORDER BY total_sold DESC
        LIMIT 5
    """)
    popular = cursor.fetchall()
    
    conn.close()
    
    return {
        "today": today,
        "popular_items": [dict(item) for item in popular]
    }

# ---------------- HEALTH CHECK ----------------
@app.get("/api/health")
def health_check():
    """Check if API is running"""
    try:
        conn = get_connection()
        conn.execute("SELECT 1")
        conn.close()
        db_status = "connected"
    except:
        db_status = "error"
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database": db_status
    }