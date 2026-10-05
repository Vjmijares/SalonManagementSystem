"""
Service Processing controller.

Laboratory Activity 14 - Develop Service Processing

Workflow: Appointment -> Customer Arrival -> Staff Assignment -> Service -> Completion

Records the actual service given. Each service on an appointment gets one
row in the service_transactions table (already created in Lab 2): it is
created when the service is STARTED and finished when it is COMPLETED.
When every service on an appointment is completed, the appointment itself
is marked "completed".

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash
from models.database import db
from models.models import Appointment, AppointmentService, ServiceTransaction, Service, Staff

processing_bp = Blueprint("processing", __name__, url_prefix="/processing")

PROCESSABLE = ("pending", "confirmed")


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


@processing_bp.route("/")
def index():
    waiting = (
        Appointment.query.filter(Appointment.status.in_(PROCESSABLE))
        .order_by(Appointment.appointment_date, Appointment.appointment_time)
        .all()
    )

    recent = []
    for t in ServiceTransaction.query.order_by(ServiceTransaction.transaction_id.desc()).limit(20).all():
        appointment = Appointment.query.get(t.appointment_id)
        service = Service.query.get(t.service_id)
        staff = Staff.query.get(t.staff_id)
        recent.append({
            "appointment_id": t.appointment_id,
            "customer": f"{appointment.customer.first_name} {appointment.customer.last_name}",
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
    for link in appointment.appointment_services:
        t = transactions.get(link.service_id)
        if t is None:
            state = "not_started"
        elif t.status == "completed":
            state = "completed"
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

    return render_template(
        "processing/process.html",
        appointment=appointment,
        problems=problems,
        rows=rows,
        total=total,
        # Starting is blocked while there are problems; finishing a service
        # that is already running only needs the appointment to still be open.
        can_start=not problems,
        can_finish=appointment.status in PROCESSABLE,
    )


@processing_bp.route("/<int:appointment_id>/start/<int:service_id>", methods=["POST"])
def start_service(appointment_id, service_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    problems = _check_ready(appointment)
    if problems:
        for p in problems:
            flash(p, "error")
        return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))

    link = AppointmentService.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if link is None:
        flash("That service isn't part of this appointment.", "error")
        return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))

    existing = ServiceTransaction.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if existing is not None:
        flash("This service has already been started.", "error")
        return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))

    db.session.add(ServiceTransaction(
        appointment_id=appointment_id,
        staff_id=appointment.staff_id,          # the verified, assigned staff member
        service_id=service_id,
        status="in_progress",
        started_at=datetime.now(),
    ))
    # The customer has arrived and service has begun, so a pending
    # appointment counts as confirmed from here on.
    if appointment.status == "pending":
        appointment.status = "confirmed"

    db.session.commit()
    flash(f"Started: {link.service.name}.", "success")
    return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))


@processing_bp.route("/<int:appointment_id>/complete/<int:service_id>", methods=["POST"])
def complete_service(appointment_id, service_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status not in PROCESSABLE:
        flash("This appointment is no longer open for processing.", "error")
        return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))

    transaction = ServiceTransaction.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if transaction is None or transaction.status != "in_progress":
        flash("That service isn't in progress.", "error")
        return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))

    transaction.status = "completed"
    transaction.completed_at = datetime.now()
    db.session.flush()

    # Update the appointment status once every service has been completed.
    needed = {link.service_id for link in appointment.appointment_services}
    done = {
        t.service_id
        for t in ServiceTransaction.query.filter_by(
            appointment_id=appointment_id, status="completed"
        ).all()
    }
    if needed and needed <= done:
        appointment.status = "completed"
        flash("All services finished. The appointment is now marked completed.", "success")
    else:
        flash("Service completed.", "success")

    db.session.commit()
    return redirect(url_for("processing.process_appointment", appointment_id=appointment_id))
