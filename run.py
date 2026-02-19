#!/usr/bin/env python3
"""
ChaiWala API - Startup Script
Run this to start the server
"""

import uvicorn
import webbrowser
from time import sleep
from database import init_database

if __name__ == "__main__":
    print("☕ ChaiWala API v2.0")
    print("=" * 50)
    
    # Initialize database
    print("\n📦 Initializing database...")
    init_database()
    
    print("\n🚀 Starting server...")
    print("📱 Open http://127.0.0.1:8000 in your browser")
    print("❌ Press Ctrl+C to stop\n")
    
    # Open browser after a short delay
    sleep(1.5)
    webbrowser.open("http://127.0.0.1:8000")
    
    # Start server
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )