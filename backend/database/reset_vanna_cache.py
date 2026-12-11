#!/usr/bin/env python3
"""
Reset Vanna ChromaDB Cache

This script clears the ChromaDB cache used by Vanna to force re-introspection
of the database schema. This is useful after database schema or data changes
(e.g., updating category names).

Vanna will automatically re-introspect the database schema on the next query.
"""
import os
import sys
import shutil
from pathlib import Path
from datetime import datetime

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from app.core.config import get_settings
except ImportError:
    print("Warning: Could not import app.config. Using default paths.")
    get_settings = None


def get_chromadb_path():
    """Get ChromaDB path from config or use default."""
    if get_settings:
        try:
            settings = get_settings()
            chromadb_path = getattr(settings, 'vanna_chromadb_path', None)
            if chromadb_path:
                return chromadb_path
        except Exception as e:
            print(f"Warning: Could not get settings: {e}")
    
    # Default paths to try
    default_paths = [
        Path(__file__).parent.parent / "app" / "chromadb",
        Path(__file__).parent.parent.parent / "backend" / "app" / "chromadb",
        Path.cwd() / "chromadb",
        Path("/app/chromadb"),  # Docker container path
    ]
    
    for path in default_paths:
        if path.exists():
            return str(path)
    
    # Return the most likely path (will be created if needed)
    return str(default_paths[0])


def reset_vanna_cache(chromadb_path: str = None, dry_run: bool = False):
    """
    Reset Vanna ChromaDB cache by deleting the ChromaDB directory.
    
    Args:
        chromadb_path: Path to ChromaDB directory. If None, will try to detect.
        dry_run: If True, only show what would be deleted without actually deleting.
    
    Returns:
        bool: True if successful, False otherwise
    """
    if chromadb_path is None:
        chromadb_path = get_chromadb_path()
    
    chromadb_path = Path(chromadb_path)
    
    print(f"Vanna ChromaDB Cache Reset")
    print(f"{'=' * 60}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"ChromaDB Path: {chromadb_path}")
    print(f"Path Exists: {chromadb_path.exists()}")
    print(f"Mode: {'DRY RUN' if dry_run else 'LIVE'}")
    print(f"{'=' * 60}\n")
    
    if not chromadb_path.exists():
        print(f"⚠️  ChromaDB directory does not exist: {chromadb_path}")
        print("   This is normal if Vanna hasn't been used yet.")
        print("   Vanna will create it automatically on first use.\n")
        return True
    
    # Check if it's actually a ChromaDB directory
    if not chromadb_path.is_dir():
        print(f"❌ Error: Path exists but is not a directory: {chromadb_path}")
        return False
    
    # List contents before deletion
    try:
        contents = list(chromadb_path.iterdir())
        if contents:
            print(f"Found {len(contents)} items in ChromaDB directory:")
            for item in contents[:10]:  # Show first 10 items
                item_type = "directory" if item.is_dir() else "file"
                size = item.stat().st_size if item.is_file() else 0
                print(f"  - {item.name} ({item_type}, {size} bytes)")
            if len(contents) > 10:
                print(f"  ... and {len(contents) - 10} more items")
        else:
            print("ChromaDB directory is empty.")
    except Exception as e:
        print(f"⚠️  Warning: Could not list directory contents: {e}")
    
    print()
    
    if dry_run:
        print("🔍 DRY RUN: Would delete ChromaDB directory and all contents.")
        print("   Run without --dry-run to actually delete.")
        return True
    
    # Confirm deletion
    print("⚠️  WARNING: This will delete all Vanna cache data!")
    print("   Vanna will automatically re-introspect the database on next query.")
    print()
    
    try:
        # Delete the entire directory
        shutil.rmtree(chromadb_path)
        print(f"✅ Successfully deleted ChromaDB directory: {chromadb_path}")
        print()
        print("📝 Next Steps:")
        print("   1. Restart the backend service (if running)")
        print("   2. Vanna will automatically re-introspect the database on next query")
        print("   3. Test with a category-related query to verify new category names are used")
        return True
    except PermissionError:
        print(f"❌ Error: Permission denied. Cannot delete {chromadb_path}")
        print("   Try running with appropriate permissions or delete manually.")
        return False
    except Exception as e:
        print(f"❌ Error deleting ChromaDB directory: {e}")
        return False


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Reset Vanna ChromaDB cache to force schema re-introspection",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Reset cache (dry run)
  python reset_vanna_cache.py --dry-run
  
  # Reset cache (live)
  python reset_vanna_cache.py
  
  # Reset specific path
  python reset_vanna_cache.py --path /app/chromadb
        """
    )
    
    parser.add_argument(
        "--path",
        type=str,
        default=None,
        help="Path to ChromaDB directory (auto-detected if not specified)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting"
    )
    
    args = parser.parse_args()
    
    success = reset_vanna_cache(
        chromadb_path=args.path,
        dry_run=args.dry_run
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

