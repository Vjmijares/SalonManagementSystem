"""
Laboratory Activity 43 - Prepare the System for Deployment

    python deploy_check.py

Checks that El Kalbo is ready to deploy and writes deployment_readiness_report.txt:

  1. Remove test data          no test-looking customers or staff left
  2. Production database       connects; every table and migration is in place
  3. System settings           strong SECRET_KEY, debug off, required files present
  4. Database optimized        the Lab 43 indexes exist
  5. Security                  no account uses a well-known password; admin exists
  6. User accounts             one active account for each of the 5 roles
  7. Installation files        requirements.txt complete, INSTALL.md, .env.example, recent backup
  8. Final testing             unit, integration and end-to-end tests pass

Read-only: it changes nothing.
"""
import glob
import os
import subprocess
import sys
import time
from datetime import datetime

from sqlalchemy import text
from werkzeug.security import check_password_hash

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

RESULTS = []          # (section, status, message)
WEAK_PASSWORDS = ["admin", "admin123", "password", "password123", "12345678", "123456789", "qwerty123",
                  "Salon2026", "Salon1203", "salon123", "changeme", "letmein1"]
REQUIRED_TABLES = [
    "service_categories", "services", "customers", "staff", "staff_schedules", "users_roles", "users",
    "appointments", "appointment_services", "service_transactions", "payments", "receipts",
    "customer_service_history", "courses", "uat_responses", "bug_reports",
]
ROLES = ["Administrator", "Manager", "Receptionist", "Staff", "Cashier"]


def check(section, ok, message, warn=False):
    status = "PASS" if ok else ("WARN" if warn else "FAIL")
    RESULTS.append((section, status, message))
    print(f"  [{status}] {message}")


def main():
    from app import create_app
    from models.database import db
    from clean_test_data import looks_like_test

    app = create_app()
    with app.app_context():
        # 2. Production database ----------------------------------------------------
        print("\n2. Production database")
        url = db.engine.url
        try:
            start = time.time()
            with db.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                ms = (time.time() - start) * 1000
                version = conn.execute(text("SHOW server_version")).scalar()
                tables = {r[0] for r in conn.execute(text(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"))}
                status_rule = conn.execute(text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conname = 'appointments_status_check'")).scalar() or ""
                indexes = {r[0] for r in conn.execute(text("SELECT indexname FROM pg_indexes WHERE schemaname = 'public'"))}
        except Exception as error:      # noqa: BLE001
            check("Database", False, f"Cannot connect to the database: {error}")
            return finish()
        check("Database", True, f"Connected to '{url.database}' on {url.host} (PostgreSQL {version}, {ms:.0f} ms)")
        missing = [t for t in REQUIRED_TABLES if t not in tables]
        check("Database", not missing, "All 16 tables exist" if not missing else "Missing tables: " + ", ".join(missing)
              + " - run the matching migration SQL")
        check("Database", "in_service" in status_rule, "Appointment status rule includes in_service (migration 008)"
              if "in_service" in status_rule else "Migration 008 not applied (in_service status)")

        # 1. Test data ----------------------------------------------------------------
        print("\n1. Remove test data")
        rows = db.session.execute(text("SELECT first_name, last_name FROM customers")).all()
        test_customers = [f"{a} {b}" for a, b in rows if looks_like_test(a, b, f"{a} {b}")]
        test_staff = [n for (n,) in db.session.execute(text("SELECT full_name FROM staff")).all() if looks_like_test(n)]
        check("Test data", not test_customers, "No test customers" if not test_customers
              else "Test customers found: " + ", ".join(test_customers) + " - run python clean_test_data.py")
        check("Test data", not test_staff, "No test staff" if not test_staff
              else "Test staff found: " + ", ".join(test_staff) + " - run python clean_test_data.py")
        drill_receipts = db.session.execute(text("SELECT COUNT(*) FROM receipts WHERE receipt_number LIKE 'DRILL-%'")).scalar()
        check("Test data", drill_receipts == 0, "No drill receipts" if not drill_receipts else f"{drill_receipts} DRILL receipts found")

        # 3. System settings ----------------------------------------------------------
        print("\n3. System settings")
        key = str(app.config.get("SECRET_KEY") or "")
        weak_key = len(key) < 32 or key.lower() in ("dev", "secret", "changeme", "dev-only-change-me")
        check("Settings", not weak_key, "SECRET_KEY is long and random" if not weak_key
              else "SECRET_KEY is short or a default - set a long random SECRET_KEY in .env")
        debug = os.environ.get("FLASK_DEBUG") == "1" or app.debug
        check("Settings", not debug, "Debug mode is off" if not debug else "Debug mode is ON - remove FLASK_DEBUG=1")
        for path in ["app.py", "config.py", "views/base.html", "assets/css/theme.css", "views/errors/error.html"]:
            check("Settings", os.path.exists(path), f"{path} present" if os.path.exists(path) else f"{path} missing")
        cookie = app.config.get("SESSION_COOKIE_HTTPONLY", True)
        check("Settings", cookie, "Session cookies are HttpOnly")

        # 4. Optimized ----------------------------------------------------------------
        print("\n4. Optimize database")
        ix = [i for i in indexes if i.startswith("ix_")]
        check("Optimize", len(ix) >= 15, f"{len(ix)} performance indexes in place" if len(ix) >= 15
              else f"Only {len(ix)} of 15 indexes - run migration 013_optimize_database.sql")

        # 5 + 6. Security and accounts --------------------------------------------------
        print("\n5. Check security")
        users = db.session.execute(text(
            "SELECT u.username, u.password_hash, u.status, r.role_name FROM users u "
            "JOIN users_roles r ON r.role_id = u.role_id ORDER BY r.role_name")).all()
        weak = []
        for u in users:
            for pw in WEAK_PASSWORDS + [u.username]:
                try:
                    if check_password_hash(u.password_hash, pw):
                        weak.append(u.username)
                        break
                except (ValueError, TypeError):
                    weak.append(u.username + " (invalid hash)")
                    break
        check("Security", not weak, "No account uses a well-known password" if not weak
              else "Change these passwords before going live: " + ", ".join(weak), warn=True)
        admins = [u for u in users if u.role_name == "Administrator" and u.status == "active"]
        check("Security", 1 <= len(admins) <= 2, f"{len(admins)} active administrator account(s)")

        print("\n6. Check user accounts")
        for role in ROLES:
            active = [u.username for u in users if u.role_name == role and u.status == "active"]
            check("Accounts", bool(active), f"{role}: {', '.join(active)}" if active else f"{role}: no active account",
                  warn=True)
        inactive = [u.username for u in users if u.status != "active"]
        if inactive:
            check("Accounts", True, "Inactive (cannot log in): " + ", ".join(inactive))

    # 7. Installation files ---------------------------------------------------------------
    print("\n7. Prepare installation files")
    req = open("requirements.txt", encoding="utf-8").read().lower() if os.path.exists("requirements.txt") else ""
    needed = {"flask": "flask", "flask-sqlalchemy": "flask-sqlalchemy", "psycopg": "psycopg", "werkzeug": "werkzeug"}
    missing_req = [name for name, word in needed.items() if word not in req]
    check("Install", not missing_req, "requirements.txt lists Flask, Flask-SQLAlchemy, psycopg, Werkzeug"
          if not missing_req else "requirements.txt is missing: " + ", ".join(missing_req))
    for path in ["INSTALL.md", ".env.example", "create_user.py", "backup.py", "restore.py"]:
        check("Install", os.path.exists(path), f"{path} present" if os.path.exists(path) else f"{path} missing")
    backups = sorted(glob.glob("backups/salon_*.dump"), key=os.path.getmtime)
    fresh = backups and (time.time() - os.path.getmtime(backups[-1])) < 7 * 86400
    check("Install", bool(fresh), f"Recent backup: {os.path.basename(backups[-1])}" if fresh
          else "No backup in the last 7 days - run python backup.py", warn=True)
    gitignore = open(".gitignore", encoding="utf-8").read() if os.path.exists(".gitignore") else ""
    check("Install", ".env" in gitignore, ".env is kept out of git (.gitignore)" if ".env" in gitignore
          else "Add .env to .gitignore so passwords are never uploaded", warn=True)

    # 8. Final testing ----------------------------------------------------------------------
    print("\n8. Perform final testing (this takes about a minute)")
    for label, script in [("Unit tests", "run_tests.py"), ("Integration tests", "run_integration_tests.py"),
                          ("End-to-end test", "run_e2e_tests.py")]:
        if not os.path.exists(script):
            check("Testing", False, f"{label}: {script} not found", warn=True)
            continue
        result = subprocess.run([sys.executable, script], capture_output=True, text=True)
        summary = [line.strip("= ") for line in result.stdout.splitlines() if " passed" in line or " failed" in line]
        check("Testing", result.returncode == 0, f"{label}: {summary[-1] if summary else 'finished'}")

    return finish()


def finish():
    fails = [r for r in RESULTS if r[1] == "FAIL"]
    warns = [r for r in RESULTS if r[1] == "WARN"]
    verdict = "READY TO DEPLOY" if not fails and not warns else (
        "READY WITH WARNINGS - fix the WARN items before going live" if not fails else "NOT READY - fix the FAIL items")
    lines = ["EL KALBO SALON MANAGEMENT SYSTEM - DEPLOYMENT READINESS REPORT",
             f"Checked on: {datetime.now():%Y-%m-%d %H:%M}", "=" * 90]
    section = None
    for sec, status, msg in RESULTS:
        if sec != section:
            lines.append(f"\n{sec}")
            section = sec
        lines.append(f"  [{status}] {msg}")
    lines += ["", "=" * 90,
              f"{sum(1 for r in RESULTS if r[1] == 'PASS')} passed, {len(warns)} warnings, {len(fails)} failed",
              f"RESULT: {verdict}"]
    with open("deployment_readiness_report.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + lines[-2] + "\n" + lines[-1])
    print("Saved to deployment_readiness_report.txt")


if __name__ == "__main__":
    main()
