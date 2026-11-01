"""
Laboratory Activity 34 - Complete System Integration

Connects every module into one workflow and shows it working:

  SERVICE REGISTRATION -> CUSTOMER REGISTRATION -> STAFF REGISTRATION
  -> STAFF AVAILABILITY -> APPOINTMENT BOOKING -> APPOINTMENT CONFIRMATION
  -> CUSTOMER ARRIVAL -> SERVICE PROCESSING -> SERVICE COMPLETION
  -> BILL CALCULATION -> PAYMENT -> RECEIPT -> CUSTOMER HISTORY
  -> REPORTS -> DASHBOARD

/workflow/                    every step with live numbers from the database,
                              plus integration checks that find records which
                              fell out of the flow (and a link to fix each one)
/workflow/journey/<id>        one appointment traced through all 15 steps

Read-only: it never changes data itself. The links go to the module that
does the work. Administrator only (the "workflow" module is not in the
PERMISSIONS map, so access_controller allows the administrator only).
"""
from datetime import date

from flask import Blueprint, current_app, render_template, url_for
from sqlalchemy import func

from models.database import db
from models.models import (
    Appointment, AppointmentService, Customer, Payment, Receipt, Service,
    ServiceTransaction, Staff, StaffSchedule,
)
from models.history import CustomerServiceHistory
from controllers.integration_controller import status_from_services, DAY_NAMES

workflow_bp = Blueprint("workflow", __name__, url_prefix="/workflow")

OPEN = ("pending", "confirmed", "in_service")


def _url(endpoint, **args):
    """Link to another module, or None if that page doesn't exist in this project."""
    try:
        return url_for(endpoint, **args)
    except Exception:                       # noqa: BLE001 - BuildError etc.
        return None


def _safe(work, fallback):
    """Run one piece of the page. If it fails, log it and show `fallback`
    instead of crashing the whole Workflow page."""
    try:
        return work()
    except Exception as error:              # noqa: BLE001 - one bad check must not break the page
        db.session.rollback()
        current_app.logger.error("Workflow page: %s", error, exc_info=error)
        return fallback


def _paid_ids():
    return {p.appointment_id for p in Payment.query.filter_by(payment_status="paid").all()}


def _count_status(status):
    return Appointment.query.filter(Appointment.status == status).count()


@workflow_bp.route("/")
def index():
    today = date.today()
    err = "(could not load - see logs/errors.log)"
    paid_ids = _safe(_paid_ids, set())
    paid_payments = _safe(lambda: Payment.query.filter_by(payment_status="paid").all(), [])
    receipt_payment_ids = _safe(lambda: {r.payment_id for r in Receipt.query.all()}, set())
    history_ids = _safe(lambda: {h.appointment_id for h in CustomerServiceHistory.query.all()}, set())
    revenue = sum((p.total_amount or 0 for p in paid_payments), 0)

    def available_staff():
        scheduled = {s.staff_id for s in StaffSchedule.query.filter_by(is_working=True).all()}
        return [s for s in Staff.query.filter_by(status="available").all() if s.staff_id in scheduled]

    completed_unpaid = _safe(lambda: [
        a for a in Appointment.query.filter_by(status="completed").all() if a.appointment_id not in paid_ids
    ], [])

    def fig(work):
        return _safe(work, err)

    steps = [
        ("Service Registration", "services", "services.list_services",
         fig(lambda: f"{Service.query.filter_by(status='active').count()} active services")),
        ("Customer Registration", "customers", "customers.list_customers",
         fig(lambda: f"{Customer.query.filter_by(status='active').count()} active customers")),
        ("Staff Registration", "staff", "staff.list_staff",
         fig(lambda: f"{Staff.query.count()} staff members")),
        ("Staff Availability", "staff", "staff.list_staff",
         fig(lambda: f"{len(available_staff())} available with a working schedule")),
        ("Appointment Booking", "appointments", "appointments.add_appointment",
         fig(lambda: f"{Appointment.query.count()} appointments booked")),
        ("Appointment Confirmation", "appointments", "appointments.list_appointments",
         fig(lambda: f"{_count_status('pending')} waiting to be confirmed")),
        ("Customer Arrival", "processing", "processing.index",
         fig(lambda: f"{_count_status('confirmed')} confirmed, ready to start")),
        ("Service Processing", "processing", "processing.index",
         fig(lambda: f"{_count_status('in_service')} in service now")),
        ("Service Completion", "processing", "processing.index",
         fig(lambda: f"{ServiceTransaction.query.filter_by(status='completed').count()} services completed")),
        ("Bill Calculation", "billing", "billing.index",
         f"{len(completed_unpaid)} completed, waiting for payment"),
        ("Payment", "payments", "payments.index",
         f"{len(paid_payments)} paid - \u20b1{revenue:,.2f} collected"),
        ("Receipt", "payments", "payments.index",
         f"{len(receipt_payment_ids)} receipts issued"),
        ("Customer History", "history", "history.index",
         f"{len(history_ids)} visits recorded"),
        ("Reports", "reports", "reports.daily",
         "daily, sales, staff, customer and revenue reports"),
        ("Dashboard", "dashboard", "dashboard.index",
         "summary of today, revenue and popular services"),
    ]

    # ---- integration checks: records that fell out of the flow -------------------
    upcoming = _safe(lambda: Appointment.query.filter(
        Appointment.status.in_(OPEN), Appointment.appointment_date >= today
    ).all(), [])
    open_appts = _safe(lambda: Appointment.query.filter(Appointment.status.in_(OPEN + ("completed",))).all(), [])

    def works_that_day(a):
        return StaffSchedule.query.filter_by(
            staff_id=a.staff_id, day_of_week=DAY_NAMES[a.appointment_date.weekday()], is_working=True
        ).first() is not None

    def status_mismatch(a):
        required = status_from_services(a)
        return required is not None and required != a.status

    check_list = [
        ("Upcoming appointments have an active customer",
         lambda: [a for a in upcoming if a.customer and (a.customer.status or "").lower() != "active"],
         "Reactivate the customer or cancel the appointment."),
        ("Upcoming appointments have staff who are available",
         lambda: [a for a in upcoming if a.staff and (a.staff.status or "").lower() != "available"],
         "Reassign the appointment (Reschedule) or mark the staff available."),
        ("Upcoming appointments fall on a staff working day",
         lambda: [a for a in upcoming if not works_that_day(a)],
         "Set the staff member's schedule, or reschedule the appointment."),
        ("Appointment status matches its service transactions",
         lambda: [a for a in open_appts if status_mismatch(a)],
         "Open it in Processing - finishing the services updates the status."),
        ("Completed appointments are paid",
         lambda: completed_unpaid,
         "Open the bill and record the payment."),
        ("Paid appointments are completed",
         lambda: [a for a in Appointment.query.filter(Appointment.appointment_id.in_(paid_ids)).all()
                  if a.status != "completed"] if paid_ids else [],
         "Finish the services in Processing."),
        ("Every paid payment has a receipt",
         lambda: [p.appointment for p in paid_payments
                  if p.payment_id not in receipt_payment_ids and p.appointment is not None],
         "Click the journey, then Issue receipt."),
        ("Every paid appointment is in the customer history",
         lambda: [p.appointment for p in paid_payments
                  if p.appointment_id not in history_ids and p.appointment is not None],
         "Click Sync on the History page."),
    ]
    checks = []
    for name, work, fix in check_list:
        rows = _safe(work, None)
        checks.append({"name": name, "rows": rows or [], "fix": fix, "failed": rows is None})

    recent = _safe(lambda: Appointment.query.order_by(
        Appointment.appointment_date.desc(), Appointment.appointment_time.desc()
    ).limit(10).all(), [])

    steps = [(name, module, _url(endpoint), figure) for name, module, endpoint, figure in steps]
    return render_template(
        "workflow/index.html",
        steps=steps,
        checks=checks,
        problems=sum(1 for c in checks if c["rows"]),
        recent=recent,
    )


@workflow_bp.route("/journey/<int:appointment_id>")
def journey(appointment_id):
    a = Appointment.query.get_or_404(appointment_id)
    links = a.appointment_services
    transactions = ServiceTransaction.query.filter_by(appointment_id=a.appointment_id).all()
    done = [t for t in transactions if t.status == "completed"]
    started = [t.started_at for t in transactions if t.started_at]
    finished = [t.completed_at for t in done if t.completed_at]
    payment = (
        Payment.query.filter_by(appointment_id=a.appointment_id, payment_status="paid")
        .order_by(Payment.payment_id.desc()).first()
    )
    receipt = Receipt.query.filter_by(payment_id=payment.payment_id).first() if payment else None
    history = CustomerServiceHistory.query.filter_by(appointment_id=a.appointment_id).first()
    schedule = StaffSchedule.query.filter_by(
        staff_id=a.staff_id, day_of_week=DAY_NAMES[a.appointment_date.weekday()], is_working=True
    ).first()
    billed = sum(
        (l.price_at_booking for l in links if l.service_id in {t.service_id for t in done}), 0
    )
    status = a.status or ""
    after_pending = status in ("confirmed", "in_service", "completed")
    all_done = bool(links) and len({t.service_id for t in done}) >= len(links)

    def fmt(dt):
        return dt.strftime("%Y-%m-%d %H:%M") if dt else ""

    # (step, state, detail, module, endpoint, url-args)   state: done / todo / stop
    steps = [
        ("Service Registration", "done" if links else "stop",
         ", ".join(f"{l.service.name} (₱{l.price_at_booking:,.2f})" for l in links) or "No services on this appointment",
         "services", "services.list_services", {}),
        ("Customer Registration", "done" if (a.customer.status or "") == "active" else "stop",
         f"{a.customer.first_name} {a.customer.last_name} - {a.customer.status}",
         "customers", "customers.list_customers", {}),
        ("Staff Registration", "done",
         f"{a.staff.full_name} ({a.staff.specialization or a.staff.position or 'Staff'})",
         "staff", "staff.staff_profile", {"staff_id": a.staff_id}),
        ("Staff Availability", "done" if schedule else "stop",
         (f"Works {DAY_NAMES[a.appointment_date.weekday()]}"
          + (f" {schedule.start_time.strftime('%H:%M')}-{schedule.end_time.strftime('%H:%M')}"
             if schedule and schedule.start_time and schedule.end_time else ""))
         if schedule else f"No working schedule on {DAY_NAMES[a.appointment_date.weekday()]}",
         "staff", "staff.staff_profile", {"staff_id": a.staff_id}),
        ("Appointment Booking", "done",
         f"{a.appointment_date.strftime('%Y-%m-%d')} at {a.appointment_time.strftime('%H:%M')}"
         + (f" (booked {fmt(a.created_at)})" if a.created_at else ""),
         "appointments", "appointments.list_appointments", {}),
        ("Appointment Confirmation", "done" if after_pending else ("stop" if status in ("cancelled", "no_show") else "todo"),
         "Confirmed" if after_pending else f"Status: {status.replace('_', ' ')}",
         "processing", "processing.process_appointment", {"appointment_id": a.appointment_id}),
        ("Customer Arrival", "done" if (transactions or status in ("in_service", "completed")) else ("todo" if status in ("pending", "confirmed") else "stop"),
         "Customer arrived, service started" if transactions else "Waiting for the customer",
         "processing", "processing.process_appointment", {"appointment_id": a.appointment_id}),
        ("Service Processing", "done" if transactions else "todo",
         f"First service started {fmt(min(started))}" if started else "No service started yet",
         "processing", "processing.process_appointment", {"appointment_id": a.appointment_id}),
        ("Service Completion", "done" if all_done else "todo",
         f"{len({t.service_id for t in done})} of {len(links)} services completed"
         + (f", last at {fmt(max(finished))}" if finished else ""),
         "processing", "processing.process_appointment", {"appointment_id": a.appointment_id}),
        ("Bill Calculation", "done" if all_done else "todo",
         f"Subtotal ₱{billed:,.2f} from completed services",
         "billing", "billing.bill", {"appointment_id": a.appointment_id}),
        ("Payment", "done" if payment else "todo",
         (f"₱{payment.total_amount:,.2f} paid by {payment.payment_method.replace('_', ' ')} on {fmt(payment.payment_date)}"
          if payment else "Not paid yet"),
         "billing", "billing.bill", {"appointment_id": a.appointment_id}),
        ("Receipt", "done" if receipt else "todo",
         f"Receipt {receipt.receipt_number}" if receipt else ("Not issued yet - click to issue" if payment else "Issued after payment"),
         "receipts", "receipts.show_by_payment", {"payment_id": payment.payment_id} if payment else None),
        ("Customer History", "done" if history else "todo",
         f"Recorded: {history.services} - ₱{history.amount:,.2f}" if history else "Recorded automatically after payment",
         "history", "history.customer_history", {"customer_id": a.customer_id}),
        ("Reports", "done" if payment else "todo",
         "Counted in the daily, sales, staff and revenue reports" if payment else "Revenue reports count it once paid",
         "reports", "reports.daily", {"date": a.appointment_date.isoformat()}),
        ("Dashboard", "done" if payment else "todo",
         "Included in the dashboard revenue" if payment else "Shows on the dashboard schedule; revenue after payment",
         "dashboard", "dashboard.index", {}),
    ]

    # The first step that isn't done is "next"
    steps = [(name, state, detail, module, _url(endpoint, **args) if args is not None else None)
             for name, state, detail, module, endpoint, args in steps]
    next_index = next((i for i, s in enumerate(steps) if s[1] != "done"), None)
    return render_template("workflow/journey.html", a=a, steps=steps, next_index=next_index)