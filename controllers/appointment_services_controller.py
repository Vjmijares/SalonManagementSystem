"""
Appointment service list controller.

Laboratory Activity 15 - Develop Multiple-Service Transactions

Lets one appointment carry several services. For each appointment it shows
the service list (service, duration, price) with an automatic subtotal and
total duration, and lets staff add or remove services.

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.database import db
from models.models import Appointment, AppointmentService, Service, ServiceTransaction
from utils.availability import (
    check_working_hours,
    check_time_conflict,
    get_total_duration,
    add_minutes,
)

appt_services_bp = Blueprint("appt_services", __name__, url_prefix="/appointments")

EDITABLE = ("pending", "confirmed")


def _back(appointment_id):
    return redirect(url_for("appt_services.appointment_services", appointment_id=appointment_id))


@appt_services_bp.route("/<int:appointment_id>/services")
def appointment_services(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    links = appointment.appointment_services

    subtotal = sum((l.price_at_booking for l in links), Decimal("0.00"))
    duration = sum(l.service.duration_minutes for l in links)
    end_time = add_minutes(appointment.appointment_time, duration) if duration else None

    started = {
        t.service_id
        for t in ServiceTransaction.query.filter_by(appointment_id=appointment_id).all()
    }
    on_appointment = {l.service_id for l in links}
    available = [
        s for s in Service.query.filter_by(status="active").order_by(Service.name).all()
        if s.service_id not in on_appointment
    ]

    return render_template(
        "appointments/services.html",
        appointment=appointment,
        links=links,
        started=started,
        subtotal=subtotal,
        duration=duration,
        end_time=end_time,
        available=available,
        editable=appointment.status in EDITABLE,
    )


@appt_services_bp.route("/<int:appointment_id>/services/add", methods=["POST"])
def add_service(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status not in EDITABLE:
        flash("Services can only be changed on pending or confirmed appointments.", "error")
        return _back(appointment_id)

    service_id = request.form.get("service_id", type=int)
    service = Service.query.get(service_id) if service_id else None
    if service is None or service.status != "active":
        flash("Please choose an active service to add.", "error")
        return _back(appointment_id)

    current = [l.service for l in appointment.appointment_services]
    if any(s.service_id == service.service_id for s in current):
        flash("That service is already on this appointment.", "error")
        return _back(appointment_id)

    # Adding a service makes the appointment longer, so make sure the longer
    # slot still fits the staff member's shift and doesn't hit another booking.
    start = appointment.appointment_time
    end = add_minutes(start, get_total_duration(current + [service]))

    problems = []
    ok, reason = check_working_hours(appointment.staff_id, appointment.appointment_date, start, end)
    if not ok:
        problems.append(reason)
    ok, reason = check_time_conflict(
        appointment.staff_id, appointment.appointment_date, start, end,
        exclude_appointment_id=appointment.appointment_id,
    )
    if not ok:
        problems.append(reason)
    if problems:
        for p in problems:
            flash(p, "error")
        return _back(appointment_id)

    db.session.add(AppointmentService(
        appointment_id=appointment.appointment_id,
        service_id=service.service_id,
        price_at_booking=service.price,
    ))
    db.session.commit()
    flash(f"Added: {service.name}.", "success")
    return _back(appointment_id)


@appt_services_bp.route("/<int:appointment_id>/services/<int:service_id>/remove", methods=["POST"])
def remove_service(appointment_id, service_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    if appointment.status not in EDITABLE:
        flash("Services can only be changed on pending or confirmed appointments.", "error")
        return _back(appointment_id)

    link = AppointmentService.query.filter_by(
        appointment_id=appointment_id, service_id=service_id
    ).first()
    if link is None:
        flash("That service isn't on this appointment.", "error")
        return _back(appointment_id)

    if len(appointment.appointment_services) <= 1:
        flash("An appointment needs at least one service. Cancel the appointment instead.", "error")
        return _back(appointment_id)

    if ServiceTransaction.query.filter_by(appointment_id=appointment_id, service_id=service_id).first():
        flash("This service has already been started, so it can't be removed.", "error")
        return _back(appointment_id)

    name = link.service.name
    db.session.delete(link)
    db.session.commit()
    flash(f"Removed: {name}.", "success")
    return _back(appointment_id)
