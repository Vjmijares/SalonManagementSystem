"""
Laboratory Activity 42 - Database Backup and Recovery

Step 4: Restore the database from a backup.

    python restore.py                 (choose from the list)
    python restore.py backups\\salon_2026-11-02_100000.dump

Before restoring it makes a safety backup of the current data, then asks you
to type RESTORE. Stop the app (Ctrl+C) first so nothing is using the database.
"""
import glob
import os
import sys

from backup import make_backup
from db_tools import BACKUP_DIR, conn_args, database_url, find_tool, print_counts, run, table_counts


def choose_backup():
    files = sorted(glob.glob(os.path.join(BACKUP_DIR, "*.dump")), reverse=True)
    if not files:
        sys.exit("No backups found in the backups folder. Run: python backup.py")
    print("Backups (newest first):")
    for i, f in enumerate(files, 1):
        print(f"  {i}. {os.path.basename(f)}  ({os.path.getsize(f) / 1024:,.1f} KB)")
    pick = input("Number of the backup to restore: ").strip()
    if not pick.isdigit() or not 1 <= int(pick) <= len(files):
        sys.exit("Cancelled.")
    return files[int(pick) - 1]


if __name__ == "__main__":
    url = database_url()
    path = sys.argv[1] if len(sys.argv) > 1 else choose_backup()
    if not os.path.exists(path):
        sys.exit(f"Backup not found: {path}")

    before = table_counts(url)
    print_counts(f"Current rows in '{url.database}':", before)
    print(f"\nThis will REPLACE all data in '{url.database}' with {os.path.basename(path)}.")
    if input("Type RESTORE to continue: ").strip() != "RESTORE":
        sys.exit("Cancelled - nothing was changed.")

    safety = make_backup("before_restore")
    print(f"Safety backup of the current data: {safety}")

    run([find_tool("pg_restore"), *conn_args(url), "--clean", "--if-exists", "--no-owner", path], url, warnings_ok=True)
    print_counts("Rows after the restore:", table_counts(url), compare=before)
    print("\nRestore complete. Start the app again: python app.py")
