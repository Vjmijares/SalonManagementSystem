"""
Laboratory Activities 29-34 - System Integration (shared checks)

Lab 30 - Integrate Customers and Appointments
    Every appointment must belong to a valid, ACTIVE, registered customer.
    - Booking re-checks the selected customer on the server.
    - A customer with upcoming appointments cannot be deactivated.

Lab 31 - Integrate Staff and Appointments
    Staff -> Availability -> Appointment: only available staff can be assigned.
    - /integration/staff-availability tells the booking form, for the chosen
      date, time and services, which staff are free (status, working day,
      shift hours, and other bookings). Unavailable staff are greyed out and
      cannot be picked.
    - Booking re-checks the chosen staff member on the server with the same
      rules, so an unavailable staff member is never saved, even if someone
      edits the form in the browser.
    - Marking a staff member unavailable / on leave warns about their
      upcoming appointments so they can be reassigned.

Lab 32 - Integrate Appointment and Service Transactions
    Appointment -> Confirmed -> In Service -> Completed.
    The status is driven by the service transactions (see
    processing_controller.sync_appointment_status). Here, a manual status
    change on the Appointments page is refused when it would disagree with
    the services actually recorded - e.g. "completed" while a service is
    still unfinished, or moving an in-service appointment back to pending.

Lab 33 - Integrate Service and Payment
    Completed Service -> Calculate Bill -> Payment -> Receipt.
    The bill is built from completed service transactions (billing_controller).
    Here, saving a payment is refused unless every booked service has been
    completed, so the amount paid always equals the completed services.

These checks run before the existing controllers, so no earlier lab's
controller had to be rewritten. Register this blueprint AFTER access_bp.
"""
from datetime import date, datetime, timedelta

from flask import Blueprint, request, redirect, url_for, flash, g, jsonify

from models.database import db
from models.models import Customer, Appointment, Staff, StaffSchedule, Service, ServiceTransaction

integration_bp = Blueprint("integration", __name__, url_prefix="/integration")

UPCOMING = ("pending", "confirmed", "in_service")
NOT_BLOCKING = ("cancelled", "no_show", "no-show", "noshow")   # these don't occupy the staff member
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DEFAULT_MINUTES = 30


# ---- Lab 30 helpers ------------------------------------------------------------

def _valid_customer(raw):
    raw = (raw or "").strip()
    if not raw:
        return None, "Please select a registered customer."
    if not raw.isdigit():
        return None, "The selected customer is not valid."
    customer = db.session.get(Customer, int(raw))
    if customer is None:
        return None, "The selected customer is not registered."
    if (customer.status or "").lower() != "active":
        return None, f"{customer.first_name} {customer.last_name} is inactive and cannot be booked."
    return customer, None


# ---- Lab 31 helpers ------------------------------------------------------------

def _appointment_minutes(appt):
    total = sum((link.service.duration_minutes or 0) for link in appt.appointment_services if link.service)
    return total or DEFAULT_MINUTES


def _fmt(t):
    return t.strftime("%H:%M")


def staff_availability(staff, day, start=None, minutes=0, ignore_appointment_id=None):
    """(available, reason) for one staff member on a date, optionally at a time."""
    status = (staff.status or "").lower()
    if status == "on_leave":
        return False, "On leave"
    if status != "available":
        return False, "Unavailable"

    day_name = DAY_NAMES[day.weekday()]
    schedule = StaffSchedule.query.filter_by(staff_id=staff.staff_id, day_of_week=day_name).first()
    if schedule is None or not schedule.is_working:
        return False, f"Does not work on {day_name}"

    if start is None:
        return True, "Works this day"

    minutes = minutes or DEFAULT_MINUTES
    start_dt = datetime.combine(day, start)
    end_dt = start_dt + timedelta(minutes=minutes)

    if schedule.start_time and schedule.end_time:
        shift_start = datetime.combine(day, schedule.start_time)
        shift_end = datetime.combine(day, schedule.end_time)
        if start_dt < shift_start or end_dt > shift_end:
            return False, f"Works {_fmt(schedule.start_time)}-{_fmt(schedule.end_time)}"

    others = Appointment.query.filter(
        Appointment.staff_id == staff.staff_id,
        Appointment.appointment_date == day,
    ).all()
    for other in others:
        if ignore_appointment_id and other.appointment_id == ignore_appointment_id:
            continue
        if (other.status or "").lower() in NOT_BLOCKING:
            continue
        o_start = datetime.combine(day, other.appointment_time)
        o_end = o_start + timedelta(minutes=_appointment_minutes(other))
        if start_dt < o_end and o_start < end_dt:
            return False, f"Booked {_fmt(o_start)}-{_fmt(o_end)}"

    return True, f"Free {_fmt(start_dt)}-{_fmt(end_dt)}"


def _parse_date(raw):
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _parse_time(raw):
    try:
        return datetime.strptime(raw, "%H:%M").time()
    except (TypeError, ValueError):
        return None


def _minutes_for(service_ids):
    ids = [int(s) for s in service_ids if str(s).isdigit()]
    if not ids:
        return 0
    return sum(s.duration_minutes or 0 for s in Service.query.filter(Service.service_id.in_(ids)).all())


# ---- Lab 32 helper ---------------------------------------------------------------

def status_from_services(appt):
    """What the appointment status must be, judging only by its service
    transactions. None = no service started yet (any manual status is fine,
    except 'completed')."""
    transactions = ServiceTransaction.query.filter_by(appointment_id=appt.appointment_id).all()
    if not transactions:
        return None
    needed = {link.service_id for link in appt.appointment_services}
    done = {t.service_id for t in transactions if t.status == "completed"}
    return "completed" if needed and needed <= done else "in_service"


# ---- API used by the booking form (Lab 31) ---------------------------------------

@integration_bp.route("/staff-availability")
def staff_availability_api():
    day = _parse_date(request.args.get("date"))
    if day is None:
        return jsonify({"staff": [], "message": "Pick a date to check staff availability."})
    start = _parse_time(request.args.get("time"))
    minutes = request.args.get("minutes", type=int) or 0

    result = []
    for s in Staff.query.order_by(Staff.full_name).all():
        ok, reason = staff_availability(s, day, start, minutes)
        result.append({"staff_id": s.staff_id, "name": s.full_name, "available": ok, "reason": reason})

    free = sum(1 for r in result if r["available"])
    when = day.strftime("%a %b %d") + (f" at {_fmt(start)}" if start else "")
    return jsonify({"staff": result, "message": f"{free} of {len(result)} staff available on {when}."})


# ---- Server-side checks before the existing controllers run ------------------------

@integration_bp.before_app_request
def integration_checks():
    if request.method != "POST" or g.get("user") is None:
        return None

    if request.endpoint == "appointments.add_appointment":
        # Lab 30: valid customer
        _, error = _valid_customer(request.form.get("customer_id"))
        if error:
            flash(error + " The appointment was not saved.", "error")
            return redirect(url_for("appointments.add_appointment"))

        # Lab 31: only available staff can be assigned
        staff_raw = (request.form.get("staff_id") or "").strip()
        staff = db.session.get(Staff, int(staff_raw)) if staff_raw.isdigit() else None
        if staff is None:
            flash("Please select a valid staff member. The appointment was not saved.", "error")
            return redirect(url_for("appointments.add_appointment"))
        day = _parse_date(request.form.get("appointment_date"))
        start = _parse_time(request.form.get("appointment_time"))
        if day and start:
            ok, reason = staff_availability(staff, day, start, _minutes_for(request.form.getlist("service_ids")))
            if not ok:
                flash(f"{staff.full_name} is not available ({reason}). The appointment was not saved.", "error")
                return redirect(url_for("appointments.add_appointment"))

    if request.endpoint == "customers.toggle_status":
        # Lab 30: don't deactivate a customer who still has upcoming appointments
        customer = db.session.get(Customer, (request.view_args or {}).get("customer_id"))
        if customer is not None and (customer.status or "").lower() == "active":
            upcoming = Appointment.query.filter(
                Appointment.customer_id == customer.customer_id,
                Appointment.status.in_(UPCOMING),
                Appointment.appointment_date >= date.today(),
            ).count()
            if upcoming:
                flash(
                    f"{customer.first_name} {customer.last_name} has {upcoming} upcoming appointment(s). "
                    "Cancel or complete them before deactivating this customer.",
                    "error",
                )
                return redirect(request.referrer or url_for("customers.list_customers"))

    if request.endpoint == "staff.set_status":
        # Lab 31: warn when a staff member with upcoming appointments becomes unavailable
        new_status = (request.form.get("status") or "").lower()
        staff = db.session.get(Staff, (request.view_args or {}).get("staff_id"))
        if staff is not None and new_status in ("unavailable", "on_leave"):
            upcoming = Appointment.query.filter(
                Appointment.staff_id == staff.staff_id,
                Appointment.status.in_(UPCOMING),
                Appointment.appointment_date >= date.today(),
            ).order_by(Appointment.appointment_date).all()
            if upcoming:
                dates = ", ".join(a.appointment_date.strftime("%b %d") for a in upcoming[:5])
                flash(
                    f"Note: {staff.full_name} has {len(upcoming)} upcoming appointment(s) ({dates}). "
                    "Reschedule them to another staff member.",
                    "error",
                )

    if request.endpoint == "appointments.set_status":
        # Lab 32: the appointment status must reflect the service transactions
        appt = db.session.get(Appointment, (request.view_args or {}).get("appointment_id"))
        new_status = (request.form.get("status") or "").strip().lower()
        if appt is not None and new_status and new_status != (appt.status or "").lower():
            required = status_from_services(appt)
            back = request.referrer or url_for("appointments.list_appointments")
            if required is None and new_status == "completed":
                flash(
                    "No services have been done on this appointment yet. Start and complete them on the "
                    "Processing page - the appointment becomes completed automatically.",
                    "error",
                )
                return redirect(back)
            if required == "in_service":
                flash(
                    "This appointment is in service (a service has started but not all are finished). "
                    "Finish the services on the Processing page - its status updates automatically.",
                    "error",
                )
                return redirect(back)
            if required == "completed":
                flash("Every service on this appointment has been completed, so it stays completed.", "error")
                return redirect(back)

    if request.endpoint == "payments.new_payment":
        # Lab 33: only completed services can be paid for
        appt = db.session.get(Appointment, (request.view_args or {}).get("appointment_id"))
        if appt is not None:
            booked = {link.service_id for link in appt.appointment_services}
            done = {
                t.service_id
                for t in ServiceTransaction.query.filter_by(
                    appointment_id=appt.appointment_id, status="completed"
                ).all()
            }
            missing = booked - done
            if not booked or missing:
                names = ", ".join(
                    link.service.name for link in appt.appointment_services if link.service_id in missing
                )
                flash(
                    "Payment not saved: only completed services can be billed. "
                    + (f"Still not completed: {names}." if names else "This appointment has no services."),
                    "error",
                )
                return redirect(url_for("billing.bill", appointment_id=appt.appointment_id))

    return None