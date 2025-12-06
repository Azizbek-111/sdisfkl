#!/usr/bin/env python3
"""
Setup script for API monitoring system.
Creates the necessary database table for logging API requests.
"""

import os
from supabase import create_client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_api_logs_table():
    """Create the api_logs table in Supabase."""
    
    supabase_url = os.getenv("SUPABASE_URL")
    supabase_key = os.getenv("SUPABASE_KEY")
    
    if not supabase_url or not supabase_key:
        print("❌ Error: SUPABASE_URL and SUPABASE_KEY must be set in environment")
        return False
    
    client = create_client(supabase_url, supabase_key)
    
    print("🔧 Setting up API monitoring...")
    print(f"📡 Connected to: {supabase_url}")
    
    # Read the SQL migration file
    with open("migrations/create_api_logs_table.sql", "r") as f:
        sql_commands = f.read()
    
    print("\n📝 SQL Migration:")
    print("=" * 60)
    print(sql_commands)
    print("=" * 60)
    
    print("\n⚠️  Please run this SQL in your Supabase SQL Editor:")
    print("   1. Go to https://supabase.com/dashboard")
    print("   2. Select your project")
    print("   3. Go to SQL Editor")
    print("   4. Paste the SQL above")
    print("   5. Run the query")
    
    print("\n✅ Once the table is created, the monitoring dashboard will be available at:")
    print("   http://151.245.140.91:8000/monitoring/dashboard")
    
    return True

if __name__ == "__main__":
    create_api_logs_table()

