"""
Laboratory Activity 42 - Database Backup and Recovery (shared helpers)

Finds the PostgreSQL tools (pg_dump, pg_restore) and reads the database
connection from config.py, so the backup scripts use the same database as
the app.
"""
import glob
import os
import shutil
import subprocess
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BACKUP_DIR = os.path.join(PROJECT_ROOT, "backups")
sys.path.insert(0, PROJECT_ROOT)

# Tables checked when verifying a backup or a restore
TABLES = [
    "service_categories", "services", "customers", "staff", "staff_schedules", "users_roles", "users",
    "appointments", "appointment_services", "service_transactions", "payments", "receipts",
    "customer_service_history", "courses", "uat_responses", "bug_reports",
]


def database_url():
    from config import Config
    return make_url(Config.SQLALCHEMY_DATABASE_URI)


def find_tool(name):
    """pg_dump / pg_restore: from PATH, or the newest C:\\Program Files\\PostgreSQL\\<ver>\\bin."""
    found = shutil.which(name)
    if found:
        return found
    candidates = glob.glob(rf"C:\Program Files\PostgreSQL\*\bin\{name}.exe")
    candidates += glob.glob(f"/usr/lib/postgresql/*/bin/{name}")

    def version(path):
        part = path.replace("\\", "/").split("/")
        for p in part:
            if p.isdigit():
                return int(p)
        return 0

    if candidates:
        return max(candidates, key=version)
    sys.exit(f"Could not find {name}. Is PostgreSQL installed? (looked in PATH and C:\\Program Files\\PostgreSQL)")


def pg_env(url):
    env = os.environ.copy()
    if url.password:
        env["PGPASSWORD"] = url.password
    return env


def conn_args(url, database=None):
    args = ["-h", url.host or "localhost", "-p", str(url.port or 5432), "-U", url.username or "postgres"]
    return args + ["-d", database or url.database]


def run(cmd, url, warnings_ok=False):
    result = subprocess.run(cmd, env=pg_env(url), capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stderr.strip()
        # pg_restore reports harmless warnings (e.g. ownership) with a non-zero code
        if warnings_ok and "errors ignored on restore" in message:
            print("Note: pg_restore finished with warnings (usually harmless):")
            print("  " + message.splitlines()[-1])
            return result
        print(message)
        sys.exit(f"Command failed: {os.path.basename(cmd[0])}")
    return result


def engine_for(url, database=None, autocommit=False):
    target = url.set(database=database) if database else url
    if autocommit:
        return create_engine(target, isolation_level="AUTOCOMMIT")
    return create_engine(target)


def table_counts(url, database=None):
    """{table: row count} for the tables that exist."""
    counts = {}
    engine = engine_for(url, database)
    with engine.connect() as conn:
        existing = {r[0] for r in conn.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))}
        for table in TABLES:
            if table in existing:
                counts[table] = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
        if "payments" in existing:
            counts["(paid total, pesos)"] = float(conn.execute(text(
                "SELECT COALESCE(SUM(total_amount), 0) FROM payments WHERE payment_status = 'paid'")).scalar())
    engine.dispose()
    return counts


def print_counts(title, counts, compare=None):
    print(f"\n{title}")
    print("-" * 60)
    for table, n in counts.items():
        mark = ""
        if compare is not None:
            mark = "  OK" if compare.get(table) == n else f"  (was {compare.get(table)})"
        print(f"  {table:<28} {n:>12}{mark}")
