"""
Laboratory Activity 42 - Database Backup and Recovery

Step 1: Create a database backup.

    python backup.py

Saves a full backup of salon_management_system (all tables and data) to
backups/salon_YYYY-MM-DD_HHMM.dump and prints how many rows each table has,
so you can check the restore later. The app can keep running.
"""
import os
from datetime import datetime

from db_tools import BACKUP_DIR, conn_args, database_url, find_tool, print_counts, run, table_counts


def make_backup(label="salon"):
    url = database_url()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = os.path.join(BACKUP_DIR, f"{label}_{datetime.now():%Y-%m-%d_%H%M%S}.dump")
    run([find_tool("pg_dump"), *conn_args(url), "-F", "c", "-f", path], url)   # -F c = compressed custom format
    return path


if __name__ == "__main__":
    url = database_url()
    print(f"Backing up database '{url.database}' ...")
    path = make_backup()
    size = os.path.getsize(path) / 1024
    print(f"Backup saved: {path}  ({size:,.1f} KB)")
    print_counts("Rows in the backup:", table_counts(url))
