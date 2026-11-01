"""
Laboratory Activity 42 - Database Backup and Recovery (complete drill)

Does all five lab steps and writes the result to backups/recovery_drill_report.txt:

  1. Create a database backup        backup of salon_management_system
  2. Insert sample transactions      a customer, appointment, service, payment, receipt
  3. Simulate data loss              payments, receipts and history wiped, customer deleted
  4. Restore the database            from the backup taken after step 2
  5. Verify restored records         every table count and the sample records match

SAFE: the drill runs on a COPY called salon_recovery_drill. Your real
database is only read (to make the backup) - never changed.

    python recovery_drill.py
"""
import os
from datetime import date, datetime, time

from sqlalchemy import text

from backup import make_backup
from db_tools import (
    BACKUP_DIR, conn_args, database_url, engine_for, find_tool, print_counts, run, table_counts,
)

DRILL_DB = "salon_recovery_drill"
LOG = []


def log(line=""):
    print(line)
    LOG.append(line)


def counts_block(title, counts, compare=None):
    log(f"\n{title}")
    for table, n in counts.items():
        mark = ""
        if compare is not None:
            mark = "  OK" if compare.get(table) == n else f"  <- was {compare.get(table)}"
        log(f"   {table:<28} {n:>12}{mark}")


def recreate_drill_db(url):
    admin = engine_for(url, "postgres", autocommit=True)
    with admin.connect() as conn:
        conn.execute(text(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = :d AND pid <> pg_backend_pid()"),
            {"d": DRILL_DB})
        conn.execute(text(f'DROP DATABASE IF EXISTS "{DRILL_DB}"'))
        conn.execute(text(f'CREATE DATABASE "{DRILL_DB}"'))
    admin.dispose()


def dump(url, database, path):
    run([find_tool("pg_dump"), *conn_args(url, database), "-F", "c", "-f", path], url)


def restore(url, database, path):
    run([find_tool("pg_restore"), *conn_args(url, database), "--clean", "--if-exists", "--no-owner", path],
        url, warnings_ok=True)


def insert_sample_transactions(url):
    """A complete paid visit, all marked DRILL so it is easy to find."""
    stamp = datetime.now().strftime("%H%M%S")
    engine = engine_for(url, DRILL_DB)
    with engine.begin() as conn:
        service = conn.execute(text("SELECT service_id, name, price FROM services ORDER BY service_id LIMIT 1")).first()
        staff = conn.execute(text("SELECT staff_id, full_name FROM staff ORDER BY staff_id LIMIT 1")).first()
        if service is None or staff is None:
            raise SystemExit("The database needs at least one service and one staff member for the drill.")
        customer_id = conn.execute(text(
            "INSERT INTO customers (first_name, last_name, contact_number, email, status, date_registered) "
            "VALUES ('Drill', :last, :phone, NULL, 'active', NOW()) RETURNING customer_id"),
            {"last": f"Test {stamp}", "phone": f"0999{stamp}0"[:11]}).scalar()
        appointment_id = conn.execute(text(
            "INSERT INTO appointments (customer_id, staff_id, appointment_date, appointment_time, notes, status, created_at) "
            "VALUES (:c, :s, :d, :t, 'DRILL - backup and recovery test', 'completed', NOW()) RETURNING appointment_id"),
            {"c": customer_id, "s": staff.staff_id, "d": date.today(), "t": time(23, 30)}).scalar()
        conn.execute(text(
            "INSERT INTO appointment_services (appointment_id, service_id, price_at_booking) VALUES (:a, :s, :p)"),
            {"a": appointment_id, "s": service.service_id, "p": service.price})
        conn.execute(text(
            "INSERT INTO service_transactions (appointment_id, staff_id, service_id, status, started_at, completed_at) "
            "VALUES (:a, :st, :s, 'completed', NOW(), NOW())"),
            {"a": appointment_id, "st": staff.staff_id, "s": service.service_id})
        payment_id = conn.execute(text(
            "INSERT INTO payments (appointment_id, subtotal, discount, total_amount, amount_paid, change_due, "
            "payment_method, payment_status, payment_date) "
            "VALUES (:a, :p, 0, :p, :p, 0, 'cash', 'paid', NOW()) RETURNING payment_id"),
            {"a": appointment_id, "p": service.price}).scalar()
        conn.execute(text("INSERT INTO receipts (payment_id, receipt_number, issued_at) VALUES (:p, :n, NOW())"),
                     {"p": payment_id, "n": f"DRILL-{stamp}"})
    engine.dispose()
    return {"customer": f"Drill Test {stamp}", "appointment_id": appointment_id, "payment_id": payment_id,
            "service": service.name, "amount": float(service.price), "staff": staff.full_name,
            "receipt": f"DRILL-{stamp}"}


def sample_still_there(url, sample):
    engine = engine_for(url, DRILL_DB)
    with engine.connect() as conn:
        found = {
            "customer": conn.execute(text("SELECT COUNT(*) FROM customers WHERE first_name = 'Drill' AND last_name = :l"),
                                     {"l": sample["customer"].replace("Drill ", "", 1)}).scalar(),
            "appointment": conn.execute(text("SELECT COUNT(*) FROM appointments WHERE appointment_id = :a"),
                                        {"a": sample["appointment_id"]}).scalar(),
            "payment": conn.execute(text("SELECT COUNT(*) FROM payments WHERE payment_id = :p AND payment_status = 'paid'"),
                                    {"p": sample["payment_id"]}).scalar(),
            "receipt": conn.execute(text("SELECT COUNT(*) FROM receipts WHERE receipt_number = :r"),
                                    {"r": sample["receipt"]}).scalar(),
        }
    engine.dispose()
    return found


def simulate_data_loss(url, sample):
    engine = engine_for(url, DRILL_DB)
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM receipts"))
        conn.execute(text("DELETE FROM customer_service_history"))
        conn.execute(text("DELETE FROM payments"))
        conn.execute(text("DELETE FROM service_transactions WHERE appointment_id = :a"), {"a": sample["appointment_id"]})
        conn.execute(text("DELETE FROM appointment_services WHERE appointment_id = :a"), {"a": sample["appointment_id"]})
        conn.execute(text("DELETE FROM appointments WHERE appointment_id = :a"), {"a": sample["appointment_id"]})
        conn.execute(text("DELETE FROM customers WHERE first_name = 'Drill'"))
    engine.dispose()


def main():
    url = database_url()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    log("EL KALBO SALON MANAGEMENT SYSTEM - BACKUP AND RECOVERY DRILL")
    log(f"Run on: {datetime.now():%Y-%m-%d %H:%M}    Database: {url.database}    Drill copy: {DRILL_DB}")
    log("=" * 78)

    # 1. Create a database backup
    log("\nSTEP 1 - Create a database backup")
    real_backup = make_backup("salon")
    log(f"   Backup of '{url.database}' saved: {os.path.relpath(real_backup)}"
        f"  ({os.path.getsize(real_backup) / 1024:,.1f} KB)")
    original = table_counts(url)
    recreate_drill_db(url)
    restore(url, DRILL_DB, real_backup)
    log(f"   Working copy '{DRILL_DB}' created from the backup (the real database is not touched).")

    # 2. Insert sample transactions
    log("\nSTEP 2 - Insert sample transactions")
    sample = insert_sample_transactions(url)
    log(f"   Customer {sample['customer']}: {sample['service']} with {sample['staff']}, "
        f"paid P{sample['amount']:,.2f}, receipt {sample['receipt']}")
    with_sample = table_counts(url, DRILL_DB)
    drill_backup = os.path.join(BACKUP_DIR, f"drill_{datetime.now():%Y-%m-%d_%H%M%S}.dump")
    dump(url, DRILL_DB, drill_backup)
    log(f"   Backup including the sample transactions: {os.path.relpath(drill_backup)}")
    counts_block("   Rows before the data loss:", with_sample)

    # 3. Simulate data loss
    log("\nSTEP 3 - Simulate data loss")
    simulate_data_loss(url, sample)
    after_loss = table_counts(url, DRILL_DB)
    log("   Deleted: all receipts, all payments, all service history, and the sample customer and appointment.")
    counts_block("   Rows after the data loss:", after_loss, compare=with_sample)

    # 4. Restore the database
    log("\nSTEP 4 - Restore the database")
    restore(url, DRILL_DB, drill_backup)
    log(f"   Restored '{DRILL_DB}' from {os.path.basename(drill_backup)}")

    # 5. Verify restored records
    log("\nSTEP 5 - Verify restored records")
    restored = table_counts(url, DRILL_DB)
    counts_block("   Rows after the restore (compared with before the loss):", restored, compare=with_sample)
    found = sample_still_there(url, sample)
    log("\n   Sample transaction records:")
    for name, n in found.items():
        log(f"   {name:<12} {'found' if n else 'MISSING'}")

    ok = restored == with_sample and all(found.values())
    log("\n" + "=" * 78)
    log(f"RESULT: {'PASSED - every record was recovered.' if ok else 'FAILED - some records did not come back.'}")
    log(f"Your real database '{url.database}' was not changed: "
        f"{'yes' if table_counts(url) == original else 'NO - check it!'}")

    report = os.path.join(BACKUP_DIR, "recovery_drill_report.txt")
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(LOG) + "\n")
    print(f"\nReport saved: {report}")

    admin = engine_for(url, "postgres", autocommit=True)
    with admin.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{DRILL_DB}"'))
    admin.dispose()
    print(f"Drill copy '{DRILL_DB}' removed.")


if __name__ == "__main__":
    main()
