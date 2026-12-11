#!/usr/bin/env python3
"""
Clear Semantic Cache (Redis Stack)

This script clears the semantic cache stored in Redis Stack (RediSearch).
This is useful after database schema or data changes to remove outdated
cached query/response pairs that may reference old data.

The cache will rebuild automatically as new queries are processed.
"""
import sys
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from redis.asyncio import Redis
    from redis.commands.search.indexDefinition import IndexDefinition, IndexType
    from redis.commands.search.field import VectorField, TextField, NumericField
    from app.core.cache_config import CacheConfig
except ImportError as e:
    print(f"Error: Could not import required modules: {e}")
    print("Make sure you're running from the backend directory and dependencies are installed.")
    sys.exit(1)


async def get_redis_client(config: Optional[CacheConfig] = None) -> Redis:
    """Get Redis client from config."""
    if config is None:
        config = CacheConfig()
    
    redis_url = config.get_redis_url()
    return Redis.from_url(redis_url, decode_responses=False)


async def get_cache_stats(redis_client: Redis, index_name: str = "llm_cache_idx") -> dict:
    """Get statistics about the semantic cache."""
    stats = {
        "index_exists": False,
        "total_keys": 0,
        "index_info": None,
        "error": None
    }
    
    try:
        # Check if index exists
        ft = redis_client.ft(index_name)
        try:
            info = await ft.info()
            stats["index_exists"] = True
            stats["index_info"] = dict(info)
        except Exception:
            stats["index_exists"] = False
        
        # Count keys with cache:llm: prefix
        keys = []
        async for key in redis_client.scan_iter(match="cache:llm:*"):
            keys.append(key)
        stats["total_keys"] = len(keys)
        
    except Exception as e:
        stats["error"] = str(e)
    
    return stats


async def clear_semantic_cache(
    redis_client: Optional[Redis] = None,
    index_name: str = "llm_cache_idx",
    dry_run: bool = False,
    recreate_index: bool = True
) -> bool:
    """
    Clear semantic cache by deleting all cache keys and optionally dropping/recreating the index.
    
    Args:
        redis_client: Redis client instance. If None, will create from config.
        index_name: Name of the RediSearch index
        dry_run: If True, only show what would be deleted without actually deleting
        recreate_index: If True, recreate the index after clearing (recommended)
    
    Returns:
        bool: True if successful, False otherwise
    """
    if redis_client is None:
        config = CacheConfig()
        redis_client = await get_redis_client(config)
    
    print(f"Semantic Cache Clear (Redis Stack)")
    print(f"{'=' * 60}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"Index Name: {index_name}")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
    print(f"{'=' * 60}\n")
    
    try:
        # Get current stats
        print("📊 Current Cache Statistics:")
        stats = await get_cache_stats(redis_client, index_name)
        
        if stats["error"]:
            print(f"⚠️  Warning: {stats['error']}")
        
        if stats["index_exists"]:
            print(f"   ✓ Index exists: {index_name}")
            if stats["index_info"]:
                num_docs = stats["index_info"].get("num_docs", "unknown")
                print(f"   ✓ Documents in index: {num_docs}")
        else:
            print(f"   ⚠️  Index does not exist: {index_name}")
        
        print(f"   ✓ Cache keys found: {stats['total_keys']}")
        print()
        
        if stats["total_keys"] == 0 and not stats["index_exists"]:
            print("ℹ️  Cache is already empty. Nothing to clear.")
            return True
        
        if dry_run:
            print("🔍 DRY RUN: Would perform the following actions:")
            print(f"   1. Delete {stats['total_keys']} cache keys with prefix 'cache:llm:*'")
            if stats["index_exists"]:
                print(f"   2. Drop RediSearch index: {index_name}")
                if recreate_index:
                    print(f"   3. Recreate RediSearch index: {index_name}")
            print()
            print("   Run without --dry-run to actually clear the cache.")
            return True
        
        # Confirm deletion
        print("⚠️  WARNING: This will delete all semantic cache data!")
        print("   The cache will rebuild automatically as new queries are processed.")
        print()
        
        # Step 1: Delete all cache keys
        print("🗑️  Step 1: Deleting cache keys...")
        keys_to_delete = []
        async for key in redis_client.scan_iter(match="cache:llm:*"):
            keys_to_delete.append(key)
        
        if keys_to_delete:
            deleted_count = await redis_client.delete(*keys_to_delete)
            print(f"   ✅ Deleted {deleted_count} cache keys")
        else:
            print("   ℹ️  No cache keys found to delete")
        
        # Step 2: Drop index if it exists
        if stats["index_exists"]:
            print(f"\n🗑️  Step 2: Dropping RediSearch index...")
            try:
                ft = redis_client.ft(index_name)
                await ft.dropindex(delete_documents=False)  # Documents already deleted above
                print(f"   ✅ Dropped index: {index_name}")
            except Exception as e:
                print(f"   ⚠️  Warning: Could not drop index: {e}")
        
        # Step 3: Recreate index if requested
        if recreate_index:
            print(f"\n🔧 Step 3: Recreating RediSearch index...")
            try:
                schema = (
                    VectorField(
                        "embedding",
                        "FLAT",
                        {
                            "TYPE": "FLOAT32",
                            "DIM": 1536,  # OpenAI embedding dimension
                            "DISTANCE_METRIC": "COSINE"
                        }
                    ),
                    TextField("query_text"),
                    TextField("response"),
                    TextField("metadata"),
                    NumericField("created_at"),
                    NumericField("ttl"),
                )
                
                definition = IndexDefinition(prefix=["cache:llm:"], index_type=IndexType.HASH)
                ft = redis_client.ft(index_name)
                await ft.create_index(fields=schema, definition=definition)
                print(f"   ✅ Recreated index: {index_name}")
            except Exception as e:
                print(f"   ⚠️  Warning: Could not recreate index: {e}")
                print("   The index will be created automatically on first cache write.")
        
        print()
        print("✅ Semantic cache cleared successfully!")
        print()
        print("📝 Next Steps:")
        print("   1. The cache will rebuild automatically as new queries are processed")
        print("   2. Test with a category-related query to verify new category names are used")
        print("   3. Monitor cache hit rates to ensure it's working correctly")
        
        return True
        
    except Exception as e:
        print(f"❌ Error clearing semantic cache: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if redis_client:
            await redis_client.aclose()


async def main_async():
    """Async main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Clear semantic cache (Redis Stack) to remove outdated query/response pairs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Clear cache (dry run)
  python clear_semantic_cache.py --dry-run
  
  # Clear cache (live)
  python clear_semantic_cache.py
  
  # Clear cache without recreating index
  python clear_semantic_cache.py --no-recreate-index
  
  # Use custom Redis connection
  REDIS_HOST=localhost REDIS_PORT=6380 python clear_semantic_cache.py
        """
    )
    
    parser.add_argument(
        "--index-name",
        type=str,
        default="llm_cache_idx",
        help="Name of the RediSearch index (default: llm_cache_idx)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting"
    )
    
    parser.add_argument(
        "--no-recreate-index",
        action="store_true",
        help="Don't recreate the index after clearing (index will be auto-created on first use)"
    )
    
    args = parser.parse_args()
    
    success = await clear_semantic_cache(
        index_name=args.index_name,
        dry_run=args.dry_run,
        recreate_index=not args.no_recreate_index
    )
    
    return 0 if success else 1


def main():
    """Main entry point."""
    try:
        exit_code = asyncio.run(main_async())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

