"""
Laboratory Activity 35 - Implement System-Wide Validation

One place that checks every form in the system before it is saved:

  1. Empty fields               customers, services, staff, appointments, payments
  2. Invalid contact numbers    Philippine mobile numbers (09XX XXX XXXX / +63)
  3. Duplicate customer records same contact number or same email
  4. Invalid service prices     more than 0, at most 100,000, 2 decimals; sane duration
  5. Invalid appointment dates  not in the past, not over 180 days ahead
  6. Appointment conflicts      the customer is already booked at that time
  7. Unavailable staff          status, working day, shift hours, other bookings
  8. Invalid payments           amount and payment method
  9. Duplicate transactions     the same booking twice, paying twice

The hook below runs before the existing controllers (register this blueprint
after access_bp and BEFORE integration_bp), so no earlier controller had to
be rewritten. A rejected form goes back to the page with a red message.

/validation/   runs every rule against sample bad inputs (nothing is saved)
               and scans the existing records for data that breaks a rule.
"""
from datetime import datetime, timedelta

from flask import Blueprint, flash, g, redirect, render_template, request

from models.database import db
from models.models import (
    Appointment, Customer, Payment, Service, ServiceTransaction, Staff,
)
from utils import validators as v
from controllers.integration_controller import (
    staff_availability, _appointment_minutes, _minutes_for, NOT_BLOCKING,
)

validation_bp = Blueprint("validation", __name__, url_prefix="/validation")


def _form(name):
    return (request.form.get(name) or "").strip()


def _back(errors):
    for e in errors:
        flash(e, "error")
    return redirect(request.referrer or request.path)


# ---- module rules (each returns a list of error messages) -------------------------

def check_customer(form_get, customer_id=None):
    errors = [e for e in (
        v.person_name(form_get("first_name"), "First name"),
        v.person_name(form_get("last_name"), "Last name"),
        v.contact_number(form_get("contact_number")),
        v.email(form_get("email")),
    ) if e]
    if errors:
        return errors

    # 3. Duplicate customer records
    phone = v.normalize_phone(form_get("contact_number"))
    mail = (form_get("email") or "").strip().lower()
    for other in Customer.query.all():
        if other.customer_id == customer_id:
            continue
        name = f"{other.first_name} {other.last_name}"
        if other.contact_number and v.normalize_phone(other.contact_number) == phone:
            return [f"Duplicate customer: {name} is already registered with contact number {other.contact_number}."]
        if mail and (other.email or "").strip().lower() == mail:
            return [f"Duplicate customer: {name} is already registered with the email {other.email}."]
    return []


def check_service(form_get, service_id=None):
    errors = [e for e in (
        v.required(form_get("name"), "Service name"),
        v.required(form_get("category_id"), "Category"),
        v.service_duration(form_get("duration_minutes")),
        v.service_price(form_get("price")),
    ) if e]
    if errors:
        return errors
    name = form_get("name").strip().lower()
    for other in Service.query.filter_by(category_id=int(form_get("category_id"))).all():
        if other.service_id != service_id and other.name.strip().lower() == name:
            return [f'A service named "{other.name}" already exists in this category.']
    return []


def check_staff(form_get):
    return [e for e in (
        v.person_name(form_get("full_name"), "Full name"),
        v.required(form_get("position"), "Position"),
        v.contact_number(form_get("contact_number"), is_required=False),
        v.email(form_get("email")),
    ) if e]


def _customer_conflict(customer_id, day, start, minutes, ignore_id=None):
    """6. The same customer can't be in two appointments at once."""
    start_dt = datetime.combine(day, start)
    end_dt = start_dt + timedelta(minutes=minutes or 30)
    for other in Appointment.query.filter_by(customer_id=customer_id, appointment_date=day).all():
        if other.appointment_id == ignore_id or (other.status or "").lower() in NOT_BLOCKING:
            continue
        o_start = datetime.combine(day, other.appointment_time)
        o_end = o_start + timedelta(minutes=_appointment_minutes(other))
        if o_start == start_dt and ignore_id is None:
            return (f"Duplicate booking: this customer already has an appointment on "
                    f"{day:%b %d} at {o_start:%H:%M} (with {other.staff.full_name}).")
        if start_dt < o_end and o_start < end_dt:
            return (f"Appointment conflict: this customer is already booked "
                    f"{o_start:%H:%M}-{o_end:%H:%M} on {day:%b %d} with {other.staff.full_name}.")
    return None


def check_booking(form_get, service_ids, now=None):
    errors = [e for e in (
        v.required(form_get("customer_id"), "Customer"),
        v.required(form_get("staff_id"), "Staff"),
    ) if e]
    if not service_ids:
        errors.append("Please pick at least one service.")
    error, day, start = v.appointment_datetime(form_get("appointment_date"), form_get("appointment_time"), now)
    if error:
        errors.append(error)
    if errors:
        return errors
    if form_get("customer_id").isdigit():
        conflict = _customer_conflict(int(form_get("customer_id")), day, start, _minutes_for(service_ids))
        if conflict:
            return [conflict]
    return []


def check_reschedule(appointment, form_get, now=None):
    error, day, start = v.appointment_datetime(form_get("appointment_date"), form_get("appointment_time"), now)
    if error:
        return [error]
    staff_raw = form_get("staff_id")
    staff = db.session.get(Staff, int(staff_raw)) if staff_raw.isdigit() else appointment.staff
    minutes = _appointment_minutes(appointment)
    ok, reason = staff_availability(staff, day, start, minutes, ignore_appointment_id=appointment.appointment_id)
    if not ok:
        return [f"{staff.full_name} is not available ({reason})."]
    conflict = _customer_conflict(appointment.customer_id, day, start, minutes, ignore_id=appointment.appointment_id)
    return [conflict] if conflict else []


def check_payment(appointment_id, form_get):
    errors = [e for e in (
        v.payment_amount(form_get("amount_paid")),
        v.payment_method(form_get("payment_method")),
    ) if e]
    if Payment.query.filter_by(appointment_id=appointment_id, payment_status="paid").first():
        errors.insert(0, "Duplicate payment: this appointment has already been paid.")
    return errors


# ---- the hook ----------------------------------------------------------------------

@validation_bp.before_app_request
def validate_forms():
    if request.method != "POST" or g.get("user") is None:
        return None
    endpoint = request.endpoint or ""
    args = request.view_args or {}

    if endpoint in ("customers.add_customer", "customers.edit_customer"):
        errors = check_customer(_form, args.get("customer_id"))
    elif endpoint in ("services.add_service", "services.edit_service"):
        errors = check_service(_form, args.get("service_id"))
    elif endpoint in ("staff.add_staff", "staff.edit_staff"):
        errors = check_staff(_form)
    elif endpoint == "appointments.add_appointment":
        errors = check_booking(_form, request.form.getlist("service_ids"))
    elif endpoint.startswith("appointments.") and "appointment_date" in request.form and args.get("appointment_id"):
        appointment = db.session.get(Appointment, args["appointment_id"])
        errors = check_reschedule(appointment, _form) if appointment else []
    elif endpoint == "payments.new_payment":
        errors = check_payment(args.get("appointment_id"), _form)
    else:
        return None

    return _back(errors) if errors else None


# ---- Validation page: test every rule, scan existing data -----------------------------

TESTS = [
    ("1. Empty fields", "Customer first name left blank", lambda: v.person_name("   ", "First name")),
    ("1. Empty fields", "Service name left blank", lambda: v.required("", "Service name")),
    ("1. Empty fields", "Booking without a date", lambda: v.appointment_datetime("", "10:00")[0]),
    ("2. Invalid contact numbers", "12345", lambda: v.contact_number("12345")),
    ("2. Invalid contact numbers", "0917-ABC-4567 (letters)", lambda: v.contact_number("0917-ABC-4567")),
    ("2. Invalid contact numbers", "0817 123 4567 (not 09...)", lambda: v.contact_number("0817 123 4567")),
    ("2. Invalid contact numbers", "+63 917 123 4567 is accepted", lambda: v.contact_number("+63 917 123 4567")),
    ("3. Duplicate customer records", "Same contact number as an existing customer", "dup_phone"),
    ("3. Duplicate customer records", "Same email as an existing customer", "dup_email"),
    ("4. Invalid service prices", "Price 0", lambda: v.service_price("0")),
    ("4. Invalid service prices", "Price -50", lambda: v.service_price("-50")),
    ("4. Invalid service prices", "Price abc", lambda: v.service_price("abc")),
    ("4. Invalid service prices", "Price 250.555 (3 decimals)", lambda: v.service_price("250.555")),
    ("4. Invalid service prices", "Duration 0 minutes", lambda: v.service_duration("0")),
    ("5. Invalid appointment dates", "Yesterday", lambda: v.appointment_datetime(
        (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d"), "10:00")[0]),
    ("5. Invalid appointment dates", "One year ahead", lambda: v.appointment_datetime(
        (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d"), "10:00")[0]),
    ("5. Invalid appointment dates", "2026-02-30 (no such date)", lambda: v.appointment_datetime("2026-02-30", "10:00")[0]),
    ("6. Appointment conflicts", "Customer booked twice at overlapping times", "conflict"),
    ("7. Unavailable staff", "Staff on leave / not working that day", "staff"),
    ("8. Invalid payments", "Amount -100", lambda: v.payment_amount("-100")),
    ("8. Invalid payments", "Amount 'abc'", lambda: v.payment_amount("abc")),
    ("8. Invalid payments", "Pays 200 for a 250 bill", lambda: v.payment_amount("200", due=250)),
    ("8. Invalid payments", "No payment method", lambda: v.payment_method("")),
    ("9. Duplicate transactions", "Paying an appointment that is already paid", "dup_payment"),
]


def _live_test(kind):
    """Tests that need real records. Returns (message, note) - message None = not testable yet."""
    if kind in ("dup_phone", "dup_email"):
        c = Customer.query.filter(
            Customer.contact_number.isnot(None) if kind == "dup_phone" else Customer.email.isnot(None)
        ).first()
        if not c:
            return None, "Needs a customer with a " + ("contact number" if kind == "dup_phone" else "email")
        form = {"first_name": "Test", "last_name": "Person",
                "contact_number": c.contact_number if kind == "dup_phone" else "09990000000",
                "email": c.email if kind == "dup_email" else ""}
        errors = check_customer(lambda k: form.get(k, ""))
        return (errors[0] if errors else None), f"using {c.first_name} {c.last_name}'s details"
    if kind == "conflict":
        a = Appointment.query.filter(~Appointment.status.in_(NOT_BLOCKING)).first()
        if not a:
            return None, "Needs an appointment"
        msg = _customer_conflict(a.customer_id, a.appointment_date,
                                 (datetime.combine(a.appointment_date, a.appointment_time) + timedelta(minutes=10)).time(), 30)
        return msg, f"10 minutes into {a.customer.first_name}'s {a.appointment_date} appointment"
    if kind == "staff":
        ten = datetime.strptime("10:00", "%H:%M").time()
        for s in Staff.query.order_by(Staff.status.desc()).all():      # unavailable / on_leave first
            for days in range(1, 8):
                day = (datetime.now() + timedelta(days=days)).date()
                ok, reason = staff_availability(s, day, ten, 30)
                if not ok:
                    return f"{s.full_name} is not available ({reason}).", f"{s.full_name}, {day:%a %b %d} 10:00"
        return None, "Needs a staff member who is unavailable or off on some day"
    if kind == "dup_payment":
        p = Payment.query.filter_by(payment_status="paid").first()
        if not p:
            return None, "Needs a paid payment"
        errors = check_payment(p.appointment_id, lambda k: {"amount_paid": "1000", "payment_method": "cash"}.get(k, ""))
        return (errors[0] if errors else None), f"payment #{p.payment_id}"
    return None, ""


def scan_existing_data():
    """Records already in the database that break a rule."""
    findings = []
    customers = Customer.query.all()
    for c in customers:
        if v.contact_number(c.contact_number or "", is_required=False):
            findings.append(("Invalid contact number", f"{c.first_name} {c.last_name}: {c.contact_number}"))
    seen = {}
    for c in customers:
        key = v.normalize_phone(c.contact_number or "")
        if key:
            if key in seen:
                findings.append(("Duplicate customer", f"{seen[key]} and {c.first_name} {c.last_name} share {c.contact_number}"))
            else:
                seen[key] = f"{c.first_name} {c.last_name}"
    for s in Service.query.all():
        if v.service_price(str(s.price)) or v.service_duration(str(s.duration_minutes)):
            findings.append(("Invalid service", f"{s.name}: ₱{s.price}, {s.duration_minutes} min"))
    paid = {}
    for p in Payment.query.filter_by(payment_status="paid").all():
        paid[p.appointment_id] = paid.get(p.appointment_id, 0) + 1
    for appointment_id, n in paid.items():
        if n > 1:
            findings.append(("Duplicate payment", f"Appointment #{appointment_id} was paid {n} times"))
    pairs = {}
    for t in ServiceTransaction.query.all():
        key = (t.appointment_id, t.service_id)
        pairs[key] = pairs.get(key, 0) + 1
    for (appointment_id, service_id), n in pairs.items():
        if n > 1:
            findings.append(("Duplicate service transaction", f"Appointment #{appointment_id}, service #{service_id}: {n} rows"))
    return findings


@validation_bp.route("/")
def index():
    results = []
    for category, case, test in TESTS:
        if callable(test):
            message, note = test(), ""
        else:
            message, note = _live_test(test)
        expect_ok = case.endswith("is accepted")
        if message is None and note.startswith("Needs"):
            result = "skip"                    # no data to test with yet
        elif (message is None) if expect_ok else (message is not None):
            result = "pass"
        else:
            result = "fail"
        results.append({"category": category, "case": case, "message": message,
                        "note": note, "result": result, "expect_ok": expect_ok})
    return render_template(
        "validation/index.html",
        results=results,
        passed=sum(1 for r in results if r["result"] == "pass"),
        findings=scan_existing_data(),
    )
