"""
Service Processing controller.

Laboratory Activity 14 - Develop Service Processing
Laboratory Activity 32 - Integrate Appointment and Service Transactions

Workflow (Lab 32):  Appointment -> Confirmed -> In Service -> Completed

The appointment status now follows its service transactions automatically:
    pending     the booking exists; the customer has not arrived yet
    confirmed   "Confirm arrival" was clicked; services can be started
    in_service  at least one service has started, not all are finished
    completed   every service on the appointment is completed

Each service on an appointment gets one row in service_transactions: it is
created when the service is STARTED and finished when it is COMPLETED.
sync_appointment_status() is the one place that turns those rows into the
appointment status, so the two can never disagree.
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash
from models.database import db
from models.models import Appointment, AppointmentService, ServiceTransaction, Service, Staff

processing_bp = Blueprint("processing", __name__, url_prefix="/processing")

# Appointments that are still open for processing
PROCESSABLE = ("pending", "confirmed", "in_service")
# Services can only be started once the appointment is confirmed
STARTABLE = ("confirmed", "in_service")

STEPS = [
    ("pending", "Appointment"),
    ("confirmed", "Confirmed"),
    ("in_service", "In Service"),
    ("completed", "Completed"),
]


def sync_appointment_status(appointment):
    """Set the appointment status from its service transactions.
    Returns the new status. The caller commits."""
    needed = {link.service_id for link in appointment.appointment_services}
    transactions = ServiceTransaction.query.filter_by(appointment_id=appointment.appointment_id).all()
    if not transactions:
        return appointment.status          # nothing started yet: leave pending/confirmed alone

    done = {t.service_id for t in transactions if t.status == "completed"}
    if needed and needed <= done:
        appointment.status = "completed"
    else:
        appointment.status = "in_service"
    return appointment.status


def _check_ready(appointment):
    """Verify the appointment, customer, and assigned staff.
    Returns a list of problems (empty list = ready to process)."""
    problems = []

    if appointment.status not in PROCESSABLE:
        problems.append(
            f"This appointment is {appointment.status.replace('_', ' ')}, "
            "so no more services can be started on it."
        )
    if appointment.customer.status != "active":
        problems.append("The customer record is inactive.")
    if appointment.staff.status in ("unavailable", "on_leave"):
        problems.append(
            f"{appointment.staff.full_name} is currently "
            f"{appointment.staff.status.replace('_', ' ')}."
        )
    return problems


def _minutes(transaction):
    if transaction.started_at and transaction.completed_at:
        return int((transaction.completed_at - transaction.started_at).total_seconds() // 60)
    return None


def _back(appointment_id):
    return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))


@processing_bp.route("/")
def index():
    waiting = (
        Appointment.query.filter(Appointment.status.in_(PROCESSABLE))
        .order_by(Appointment.appointment_date, Appointment.appointment_time)
        .all()
    )

    recent = []
    for t in ServiceTransaction.query.order_by(ServiceTransaction.transaction_id.desc()).limit(20).all():
        appointment = db.session.get(Appointment, t.appointment_id)
        service = db.session.get(Service, t.service_id)
        staff = db.session.get(Staff, t.staff_id)
        recent.append({
            "appointment_id": t.appointment_id,
            "customer": f"{appointment.customer.first_name} {appointment.customer.last_name}",
            "appointment_status": appointment.status,
            "service": service.name if service else "—",
            "staff": staff.full_name if staff else "—",
            "status": t.status,
            "started_at": t.started_at,
            "completed_at": t.completed_at,
            "minutes": _minutes(t),
        })

    return render_template("processing/index.html", waiting=waiting, recent=recent)


@processing_bp.route("/<int:appointment_id>")
def process_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    problems = _check_ready(appointment)

    transactions = {
        t.service_id: t
        for t in ServiceTransaction.query.filter_by(appointment_id=appointment_id).all()
    }

    rows = []
    total = 0
    done = 0
    for link in appointment.appointment_services:
        t = transactions.get(link.service_id)
        if t is None:
            state = "not_started"
        elif t.status == "completed":
            state = "completed"
            done += 1
        else:
            state = "in_progress"
        total += link.price_at_booking
        rows.append({
            "service": link.service,
            "price": link.price_at_booking,
            "transaction": t,
            "state": state,
            "minutes": _minutes(t) if t else None,
        })

    step_keys = [key for key, _ in STEPS]
    current_step = step_keys.index(appointment.status) if appointment.status in step_keys else -1

    return render_template(
        "processing/process.html",
        appointment=appointment,
        problems=problems,
        rows=rows,
        total=total,
        done=done,
        steps=STEPS,
        current_step=current_step,
        can_confirm=not problems and appointment.status == "pending",
        can_start=not problems and appointment.status in STARTABLE,
        can_finish=appointment.status in PROCESSABLE,
    )


@processing_bp.route("/<int:appointment_id>/confirm", methods=["POST"])
def confirm_appointment(appointment_id):
    """Step 1 -> 2: the customer has arrived, so the appointment is confirmed."""
    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status != "pending":
        flash(f"This appointment is already {appointment.status.replace('_', ' ')}.", "error")
        return _back(appointment_id)

    problems = _check_ready(appointment)
    if problems:
        for p in problems:
            flash(p, "error")
        return _back(appointment_id)

    appointment.status = "confirmed"
    db.session.commit()
    flash("Customer arrival confirmed. The appointment is now confirmed - you can start the services.", "success")
    return _back(appointment_id)


@processing_bp.route("/<int:appointment_id>/start/<int:service_id>", methods=["POST"])
def start_service(appointment_id, service_id):
    """Step 2 -> 3: the first service started puts the appointment In Service."""
    appointment = Appointment.query.get_or_404(appointment_id)

    problems = _check_ready(appointment)
    if problems:
        for p in problems:
            flash(p, "error")
        return _back(appointment_id)

    if appointment.status not in STARTABLE:
        flash("Confirm the customer's arrival first, then start the services.", "error")
        return _back(appointment_id)

    link = AppointmentService.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if link is None:
        flash("That service isn't part of this appointment.", "error")
        return _back(appointment_id)

    existing = ServiceTransaction.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if existing is not None:
        flash("This service has already been started.", "error")
        return _back(appointment_id)

    db.session.add(ServiceTransaction(
        appointment_id=appointment_id,
        staff_id=appointment.staff_id,          # the verified, assigned staff member
        service_id=service_id,
        status="in_progress",
        started_at=datetime.now(),
    ))
    db.session.flush()
    sync_appointment_status(appointment)        # -> in_service
    db.session.commit()

    flash(f"Started: {link.service.name}. The appointment is now in service.", "success")
    return _back(appointment_id)


@processing_bp.route("/<int:appointment_id>/complete/<int:service_id>", methods=["POST"])
def complete_service(appointment_id, service_id):
    """Step 3 -> 4: when the last service is completed, so is the appointment."""
    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status not in PROCESSABLE:
        flash("This appointment is no longer open for processing.", "error")
        return _back(appointment_id)

    transaction = ServiceTransaction.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if transaction is None or transaction.status != "in_progress":
        flash("That service isn't in progress.", "error")
        return _back(appointment_id)

    transaction.status = "completed"
    transaction.completed_at = datetime.now()
    db.session.flush()

    new_status = sync_appointment_status(appointment)
    db.session.commit()

    if new_status == "completed":
        flash("All services finished. The appointment is now marked completed.", "success")
    else:
        flash("Service completed. The appointment stays in service until every service is done.", "success")
    return _back(appointment_id)