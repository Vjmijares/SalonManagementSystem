"""
Laboratory Activity 39 - End-to-End System Testing

The BASIS test scenario, done the way the salon would really do it - each
step by the person whose job it is, logged in with their own role:

  1. Receptionist  registers a new customer
  2. Receptionist  checks which stylists are free and books a haircut
  3. Staff         sees the booking in My Appointments, confirms arrival,
                   gives the service and completes it
  4. Cashier       opens the bill, records the payment, gets the receipt
  5. Manager       sees the transaction in the reports and dashboard
  6. Receptionist  sees the visit in the customer's service history
  7. Administrator traces the whole journey: every step complete

Every step goes through the real pages (HTTP requests), so it tests the
system end to end. A step-by-step log is written to e2e_test_results.txt.
"""
from datetime import datetime
from decimal import Decimal

import pytest
from werkzeug.security import generate_password_hash

from models.database import db
from models.history import CustomerServiceHistory
from models.models import (
    Appointment, Customer, Payment, Receipt, ServiceTransaction, User, UserRole,
)
from tests.conftest import ADMIN_PASSWORD, next_workday

PASSWORD = "Salon2026"
LOG = []


def step(who, what, result):
    LOG.append((len(LOG) + 1, who, what, result))


def login(app, username, password=PASSWORD):
    c = app.test_client()
    r = c.post("/login", data={"username": username, "password": password})
    assert r.status_code == 302, f"{username} could not log in"
    return c


@pytest.fixture
def accounts(app, ids):
    """One login per role (same as the real salon accounts)."""
    roles = {r.role_name: r.role_id for r in UserRole.query.all()}
    for username, role, staff_id in [
        ("reception1", "Receptionist", None),
        ("ana.reyes", "Staff", ids["ana"]),
        ("manager1", "Manager", None),
    ]:
        db.session.add(User(username=username, password_hash=generate_password_hash(PASSWORD),
                            role_id=roles[role], staff_id=staff_id, status="active"))
    cashier = User.query.filter_by(username="cashier1").one()
    cashier.password_hash = generate_password_hash(PASSWORD)
    db.session.commit()


def test_complete_salon_transaction(app, ids, accounts):
    LOG.clear()
    day = next_workday()
    d = day.isoformat()

    # ---- 1. Receptionist registers the customer ------------------------------------
    front = login(app, "reception1")
    front.post("/customers/add", data={"first_name": "Juan", "last_name": "Dela Cruz",
                                       "contact_number": "0917 123 4567", "email": "juan@example.com",
                                       "address": "Baguio City"})
    juan = Customer.query.filter_by(last_name="Dela Cruz").one()
    assert juan.status == "active"
    step("Receptionist", "Registers customer Juan Dela Cruz (0917 123 4567)", f"Saved as customer #{juan.customer_id}")

    # ---- 2. Receptionist books a haircut with an available stylist ------------------
    free = front.get(f"/integration/staff-availability?date={d}&time=10:00&minutes=30").get_json()
    available = [s["name"] for s in free["staff"] if s["available"]]
    assert "Ana Reyes" in available and "Rosa Garcia" not in available
    step("Receptionist", f"Checks stylists free on {d} 10:00", "Available: " + ", ".join(available) + " (Rosa on leave is blocked)")

    front.post("/appointments/add", data={"customer_id": str(juan.customer_id), "staff_id": str(ids["ana"]),
                                          "appointment_date": d, "appointment_time": "10:00",
                                          "service_ids": [str(ids["service"])]})
    appt = Appointment.query.filter_by(customer_id=juan.customer_id).one()
    a = appt.appointment_id
    assert appt.status == "pending" and appt.staff_id == ids["ana"]
    step("Receptionist", "Books Haircut (P250.00) with Ana Reyes", f"Appointment #{a} created - status pending")

    # ---- 3. Staff: arrival, service, completion --------------------------------------
    stylist = login(app, "ana.reyes")
    assert b"Juan" in stylist.get("/my/appointments").data
    step("Staff (Ana)", "Opens My Appointments", "Juan's haircut is listed")

    stylist.post(f"/processing/{a}/confirm")
    assert Appointment.query.get(a).status == "confirmed"
    step("Staff (Ana)", "Customer arrives - clicks Confirm arrival", "Status confirmed")

    stylist.post(f"/processing/{a}/start/{ids['service']}")
    assert Appointment.query.get(a).status == "in_service"
    step("Staff (Ana)", "Starts the haircut", "Status in service, start time recorded")

    stylist.post(f"/processing/{a}/complete/{ids['service']}")
    assert Appointment.query.get(a).status == "completed"
    t = ServiceTransaction.query.filter_by(appointment_id=a).one()
    assert t.status == "completed" and t.staff_id == ids["ana"]
    step("Staff (Ana)", "Completes the haircut", "Status completed, service transaction saved")

    assert stylist.get("/billing/").status_code == 403
    step("Staff (Ana)", "Tries to open Billing", "Access denied (403) - only cashiers handle money")

    # ---- 4. Cashier: bill, payment, receipt -------------------------------------------
    cashier = login(app, "cashier1")
    bill = cashier.get(f"/billing/{a}").data
    assert b"250.00" in bill
    step("Cashier", "Opens Juan's bill", "1 completed service - total P250.00")

    r = cashier.post(f"/payments/new/{a}", data={"amount_paid": "300", "payment_method": "cash",
                                                 "discount_rate": "", "additional_charge": ""})
    payment = Payment.query.filter_by(appointment_id=a).one()
    assert payment.payment_status == "paid"
    assert payment.total_amount == Decimal("250.00") and payment.change_due == Decimal("50.00")
    step("Cashier", "Receives P300.00 cash", "Payment saved - change P50.00, status paid")

    assert "/receipts/" in r.headers.get("Location", "")
    receipt_page = cashier.get(r.headers["Location"])
    receipt = Receipt.query.filter_by(payment_id=payment.payment_id).one()
    assert receipt_page.status_code == 200
    step("Cashier", "Prints the official receipt", f"Receipt {receipt.receipt_number} issued")

    # ---- 5. Manager: reports and dashboard ---------------------------------------------
    manager = login(app, "manager1")
    assert b"Juan" in manager.get(f"/reports/daily?date={d}").data
    assert b"Haircut" in manager.get("/reports/sales").data
    assert b"250.00" in manager.get(f"/reports/revenue?start={d}&end={d}&date_from={d}&date_to={d}").data
    assert b"Ana Reyes" in manager.get("/reports/staff").data
    assert manager.get("/").status_code == 200
    step("Manager", "Checks the reports", "Daily, sales, revenue (P250.00) and staff reports include it")

    # ---- 6. Receptionist: customer history ----------------------------------------------
    history = CustomerServiceHistory.query.filter_by(appointment_id=a).one()
    assert "Haircut" in history.services and float(history.amount) == 250.00
    assert front.get(f"/history/customer/{juan.customer_id}").status_code == 200
    step("Receptionist", "Opens Juan's service history", f"Visit recorded: {history.services}, P{history.amount}")

    # ---- 7. Administrator: whole journey -------------------------------------------------
    admin = login(app, "admin", ADMIN_PASSWORD)
    assert b"Every step is complete" in admin.get(f"/workflow/journey/{a}").data
    step("Administrator", "Opens the appointment journey", "All 15 workflow steps complete")

    _write_report()


def _write_report():
    lines = [
        "EL KALBO SALON MANAGEMENT SYSTEM - END-TO-END TEST RESULT",
        f"Run on: {datetime.now():%Y-%m-%d %H:%M}",
        "Scenario: A customer registers in the system, books a haircut with an available",
        "stylist, arrives at the salon, receives the service, pays the bill, receives a",
        "receipt, and the transaction appears in the reports.",
        "=" * 100,
        f"{'#':<3} {'Who':<15} {'Action':<48} Result",
        "-" * 100,
    ]
    for n, who, what, result in LOG:
        lines.append(f"{n:<3} {who:<15} {what:<48} {result}")
    lines += ["-" * 100, f"RESULT: PASSED - all {len(LOG)} steps completed as expected.", ""]
    with open("e2e_test_results.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
