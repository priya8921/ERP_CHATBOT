#!/usr/bin/env python3
"""
Export database tables to CSV files for Google Sheets import.

This script uses psycopg2 (more commonly available) instead of asyncpg.
If psycopg2 is not installed, use the shell script instead: ./export_to_csv.sh
"""
import csv
import os
import sys
from pathlib import Path

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    print("❌ Error: psycopg2 is not installed.")
    print("\n📦 Install it with:")
    print("   pip install psycopg2-binary")
    print("\n💡 OR use the shell script instead (no dependencies needed):")
    print("   ./backend/database/export_to_csv.sh")
    sys.exit(1)

# Database connection settings
DB_CONFIG = {
    "host": "localhost",
    "port": 5434,  # Docker mapped port
    "database": "procurement_db",
    "user": "procurement_user",
    "password": "procurement_pass"
}

# Output directory
OUTPUT_DIR = Path(__file__).parent / "exports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def export_table_to_csv(conn, table_name: str, output_file: Path):
    """Export a single table to CSV."""
    print(f"Exporting {table_name}...")
    
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        # Get all data
        query = f'SELECT * FROM "{table_name}"'
        cur.execute(query)
        rows = cur.fetchall()
        
        if not rows:
            print(f"  ⚠️  Table {table_name} is empty")
            return
        
        # Get column names from first row
        column_names = list(rows[0].keys())
        
        # Write to CSV
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(column_names)
            
            for row in rows:
                writer.writerow([str(val) if val is not None else '' for val in row.values()])
        
        print(f"  ✅ Exported {len(rows)} rows to {output_file}")


def export_all_tables():
    """Export all tables to CSV files."""
    print("Connecting to database...")
    
    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        print("\n💡 Make sure Docker containers are running:")
        print("   docker-compose up -d")
        sys.exit(1)
    
    try:
        # Get all table names
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            tables = cur.fetchall()
        
        print(f"\nFound {len(tables)} tables. Exporting...\n")
        
        # Export each table
        for (table_name,) in tables:
            output_file = OUTPUT_DIR / f"{table_name}.csv"
            export_table_to_csv(conn, table_name, output_file)
        
        print(f"\n✅ All tables exported to: {OUTPUT_DIR.absolute()}")
        print(f"\n📊 Files created:")
        for csv_file in sorted(OUTPUT_DIR.glob("*.csv")):
            file_size = csv_file.stat().st_size / 1024  # KB
            print(f"   • {csv_file.name} ({file_size:.1f} KB)")
        
    finally:
        conn.close()


if __name__ == "__main__":
    export_all_tables()

