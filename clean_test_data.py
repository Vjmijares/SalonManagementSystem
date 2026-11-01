"""
Laboratory Activity 43 - Prepare the System for Deployment
Step: Remove test data

    python clean_test_data.py

Finds records that look like test data, shows them, makes a backup first,
and deletes them only after you type DELETE:
  - customers named "Drill ..." / "Test ..." or with keyboard-mash names (e.g. "ssdfsdfs"),
    together with their appointments, payments, receipts and history
  - staff with test / keyboard-mash names (deleted, or set Unavailable if they
    already have appointments, so past records stay correct)

Nothing else is touched. Needs the Lab 42 files (backup.py, db_tools.py).
"""
import re
import sys

from sqlalchemy import text

from backup import make_backup
from db_tools import database_url, engine_for

TEST_WORDS = re.compile(r"\b(test|drill|sample|dummy|asdf|qwerty|sdf)\b", re.IGNORECASE)


def looks_like_test(*names):
    for name in names:
        name = (name or "").strip()
        if not name:
            continue
        if TEST_WORDS.search(name):
            return True
        letters = re.sub(r"[^a-z]", "", name.lower())
        if len(letters) >= 4 and not re.search(r"[aeiouy]", letters):   # no vowels: "ssdfsdfs"
            return True
        if re.search(r"(.)\1\1", letters):                               # "aaaa", "xxxx"
            return True
    return False


def main():
    url = database_url()
    engine = engine_for(url)
    with engine.connect() as conn:
        customers = [r for r in conn.execute(text(
            "SELECT customer_id, first_name, last_name, contact_number FROM customers ORDER BY customer_id"))
            if looks_like_test(r.first_name, r.last_name, f"{r.first_name} {r.last_name}")]
        staff = [r for r in conn.execute(text("SELECT staff_id, full_name FROM staff ORDER BY staff_id"))
                 if looks_like_test(r.full_name)]
        staff_with_appts = {r[0] for r in conn.execute(text("SELECT DISTINCT staff_id FROM appointments"))}

    if not customers and not staff:
        print("No test data found. The database is clean.")
        return

    print("These records look like test data:\n")
    for c in customers:
        print(f"  Customer #{c.customer_id}: {c.first_name} {c.last_name} ({c.contact_number or 'no number'})"
              " - and all their appointments, payments and receipts")
    for s in staff:
        action = "set to Unavailable (has appointments)" if s.staff_id in staff_with_appts else "delete"
        print(f"  Staff #{s.staff_id}: {s.full_name} - {action}")

    print("\nCheck the list. If a real customer or staff member is listed, type NO and remove them by hand.")
    if input("Type DELETE to remove these test records: ").strip() != "DELETE":
        sys.exit("Cancelled - nothing was changed.")

    path = make_backup("before_cleanup")
    print(f"Backup made first: {path}")

    ids = [c.customer_id for c in customers]
    with engine.begin() as conn:
        if ids:
            appt = "SELECT appointment_id FROM appointments WHERE customer_id = ANY(:ids)"
            conn.execute(text(f"DELETE FROM receipts WHERE payment_id IN "
                              f"(SELECT payment_id FROM payments WHERE appointment_id IN ({appt}))"), {"ids": ids})
            conn.execute(text("DELETE FROM customer_service_history WHERE customer_id = ANY(:ids)"), {"ids": ids})
            conn.execute(text(f"DELETE FROM payments WHERE appointment_id IN ({appt})"), {"ids": ids})
            conn.execute(text(f"DELETE FROM service_transactions WHERE appointment_id IN ({appt})"), {"ids": ids})
            conn.execute(text(f"DELETE FROM appointment_services WHERE appointment_id IN ({appt})"), {"ids": ids})
            conn.execute(text("DELETE FROM appointments WHERE customer_id = ANY(:ids)"), {"ids": ids})
            conn.execute(text("DELETE FROM customers WHERE customer_id = ANY(:ids)"), {"ids": ids})
        for s in staff:
            if s.staff_id in staff_with_appts:
                conn.execute(text("UPDATE staff SET status = 'unavailable' WHERE staff_id = :i"), {"i": s.staff_id})
            else:
                conn.execute(text("UPDATE users SET staff_id = NULL WHERE staff_id = :i"), {"i": s.staff_id})
                conn.execute(text("DELETE FROM staff_schedules WHERE staff_id = :i"), {"i": s.staff_id})
                conn.execute(text("DELETE FROM staff WHERE staff_id = :i"), {"i": s.staff_id})
    engine.dispose()
    print(f"\nDone: {len(customers)} test customer(s) removed, {len(staff)} test staff record(s) cleaned.")
    print("If anything was removed by mistake: python restore.py and pick the before_cleanup backup.")


if __name__ == "__main__":
    main()
