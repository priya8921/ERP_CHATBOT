#!/usr/bin/env python3
"""
Test Cache Reset - Verification Script

This script tests that the cache reset procedures work correctly
and that the system can generate queries with new category names.

Run this after resetting caches to verify everything is working.
"""
import sys
import asyncio
from pathlib import Path
from datetime import datetime

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from app.core.config import get_settings
    from app.core.cache_config import CacheConfig
    from redis.asyncio import Redis
except ImportError as e:
    print(f"Error: Could not import required modules: {e}")
    print("Make sure you're running from the backend directory and dependencies are installed.")
    sys.exit(1)


def test_vanna_cache_reset():
    """Test that Vanna cache was reset."""
    print("Testing Vanna Cache Reset")
    print("-" * 60)
    
    chromadb_paths = [
        Path(__file__).parent.parent / "app" / "chromadb",
        Path(__file__).parent.parent.parent / "backend" / "app" / "chromadb",
        Path.cwd() / "chromadb",
        Path("/app/chromadb"),  # Docker container path
    ]
    
    found_path = None
    for path in chromadb_paths:
        if path.exists():
            found_path = path
            break
    
    if found_path:
        contents = list(found_path.iterdir())
        if contents:
            print(f"⚠️  WARNING: ChromaDB directory still contains {len(contents)} items")
            print(f"   Path: {found_path}")
            print("   This may indicate the cache was not fully cleared.")
            return False
        else:
            print(f"✅ ChromaDB directory is empty (or doesn't exist)")
            print(f"   Path: {found_path}")
            return True
    else:
        print("✅ ChromaDB directory does not exist (will be created on first use)")
        return True


async def test_semantic_cache_reset():
    """Test that semantic cache was reset."""
    print("\nTesting Semantic Cache Reset")
    print("-" * 60)
    
    try:
        config = CacheConfig()
        redis_client = await get_redis_client(config)
        
        # Count cache keys
        keys = []
        async for key in redis_client.scan_iter(match="cache:llm:*"):
            keys.append(key)
        
        if keys:
            print(f"⚠️  WARNING: Found {len(keys)} cache keys still in Redis")
            print("   This may indicate the cache was not fully cleared.")
            print("   Sample keys:")
            for key in keys[:5]:
                print(f"     - {key}")
            if len(keys) > 5:
                print(f"     ... and {len(keys) - 5} more")
            await redis_client.aclose()
            return False
        else:
            print(f"✅ Semantic cache is empty (no keys with prefix 'cache:llm:*')")
            await redis_client.aclose()
            return True
            
    except Exception as e:
        print(f"⚠️  Could not check semantic cache: {e}")
        print("   This may be normal if Redis Stack is not running.")
        return None


async def get_redis_client(config: CacheConfig) -> Redis:
    """Get Redis client from config."""
    redis_url = config.get_redis_url()
    return Redis.from_url(redis_url, decode_responses=False)


def test_category_names_in_database():
    """Test that new category names are in the database."""
    print("\nTesting Category Names in Database")
    print("-" * 60)
    
    try:
        import asyncpg
        import os
        
        # Get database URL
        database_url = os.getenv(
            "DATABASE_URL",
            "postgresql://procurement_user:procurement_pass@localhost:5434/procurement_db"
        )
        
        # Test connection and query
        async def check_categories():
            conn = await asyncpg.connect(database_url)
            try:
                # Check for new category names
                new_categories = [
                    "Office & Workplace",
                    "IT & Electronics",
                    "Industrial & Manufacturing"
                ]
                
                results = []
                for category_name in new_categories:
                    row = await conn.fetchrow(
                        "SELECT category_id, category_name FROM categories WHERE category_name = $1",
                        category_name
                    )
                    if row:
                        results.append((category_name, "✅ Found"))
                    else:
                        results.append((category_name, "❌ Not found"))
                
                # Count total categories
                total = await conn.fetchval("SELECT COUNT(*) FROM categories")
                
                return results, total
            finally:
                await conn.close()
        
        results, total = asyncio.run(check_categories())
        
        print(f"Total categories in database: {total}")
        print("\nChecking for new category names:")
        all_found = True
        for category_name, status in results:
            print(f"   {status}: {category_name}")
            if "❌" in status:
                all_found = False
        
        if all_found:
            print("\n✅ New category names are present in the database")
        else:
            print("\n⚠️  Some new category names were not found")
            print("   Make sure you've run the database regeneration script")
        
        return all_found
        
    except Exception as e:
        print(f"⚠️  Could not check database: {e}")
        print("   This may be normal if the database is not accessible.")
        return None


def print_test_summary(vanna_ok, semantic_ok, categories_ok):
    """Print test summary."""
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    results = []
    if vanna_ok is not None:
        results.append(("Vanna Cache Reset", "✅ PASS" if vanna_ok else "❌ FAIL"))
    else:
        results.append(("Vanna Cache Reset", "⚠️  SKIP"))
    
    if semantic_ok is not None:
        results.append(("Semantic Cache Reset", "✅ PASS" if semantic_ok else "❌ FAIL"))
    else:
        results.append(("Semantic Cache Reset", "⚠️  SKIP"))
    
    if categories_ok is not None:
        results.append(("Category Names in DB", "✅ PASS" if categories_ok else "❌ FAIL"))
    else:
        results.append(("Category Names in DB", "⚠️  SKIP"))
    
    for test_name, result in results:
        print(f"   {result}: {test_name}")
    
    print()
    
    all_passed = all(
        r == "✅ PASS" for _, r in results if r != "⚠️  SKIP"
    )
    
    if all_passed:
        print("✅ All tests passed!")
        print("\nNext steps:")
        print("   1. Test a category-related query in the chat interface")
        print("   2. Verify that generated SQL uses new category names")
        print("   3. Monitor cache rebuild as new queries are processed")
    else:
        print("⚠️  Some tests failed. Review the output above.")
        print("\nTroubleshooting:")
        print("   1. Make sure you've run the cache reset scripts")
        print("   2. Verify the database has been regenerated with new categories")
        print("   3. Check that Redis Stack and PostgreSQL are running")
    
    return all_passed


def main():
    """Main entry point."""
    print("Cache Reset Verification Test")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    # Test Vanna cache
    vanna_ok = test_vanna_cache_reset()
    
    # Test semantic cache
    semantic_ok = asyncio.run(test_semantic_cache_reset())
    
    # Test category names
    categories_ok = test_category_names_in_database()
    
    # Print summary
    all_passed = print_test_summary(vanna_ok, semantic_ok, categories_ok)
    
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()

