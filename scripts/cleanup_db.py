#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database cleanup script
Clean up unused database files
"""

import os
import shutil
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
print(f"Project root: {PROJECT_ROOT}")

# Databases to keep (currently in use)
KEEP_DBS = {
    PROJECT_ROOT / "data/db/vector_store.db",
}

# Databases to delete
DELETE_DBS = [
    PROJECT_ROOT / "data/db/test_vector_store.db",
    PROJECT_ROOT / "api_server/data/vector_store.db",
    PROJECT_ROOT / "data/vector_store.db",
]

print("\n=== Database Cleanup Report ===")
print(f"\nDatabases to KEEP:")
for db in KEEP_DBS:
    size = db.stat().st_size if db.exists() else 0
    print(f"  [KEEP] {db} ({size:,} bytes)")

print(f"\nDatabases to DELETE:")
for db in DELETE_DBS:
    if db.exists():
        size = db.stat().st_size
        print(f"  [DELETE] {db} ({size:,} bytes)")
    else:
        print(f"  [SKIP] {db} (not exists)")

# Confirm deletion
print("\nCleaning up...")
deleted_count = 0
for db in DELETE_DBS:
    try:
        if db.exists():
            os.remove(db)
            print(f"  [OK] Deleted: {db.name}")
            deleted_count += 1
    except Exception as e:
        print(f"  [FAIL] Failed to delete {db.name}: {e}")

# Check if api_server/data directory is empty
api_server_data = PROJECT_ROOT / "api_server/data"
if api_server_data.exists() and not list(api_server_data.iterdir()):
    try:
        os.rmdir(api_server_data)
        print(f"  [OK] Deleted empty directory: api_server/data")
    except Exception as e:
        print(f"  [FAIL] Failed to delete directory: {e}")

print(f"\n=== Cleanup Complete ===")
print(f"\nDeleted {deleted_count} database file(s)")
print("\nCurrent database structure:")
print("  data/db/vector_store.db - Main database (using new architecture)")
print("\nTable structure (4 tables per knowledge base):")
print("  - vec_{kb_name} - Vector table")
print("  - kb_{kb_name} - Knowledge base metadata")
print("  - files_{kb_name} - Files table")
print("  - metadata_{kb_name} - Document metadata table")
