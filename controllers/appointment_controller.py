"""
Appointment Registration controller.

Laboratory Activity 10 - Develop Appointment Registration
Laboratory Activity 11 - Implement Appointment Availability Checking
Laboratory Activity 12 - Develop Appointment Management

REPLACE your existing controllers/appointment_controller.py with this
whole file — keeps everything from Labs 10-11 and adds search,
reschedule, and the "no_show" status from Lab 12.
"""
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.database import db
from models.models import Appointment, AppointmentService, Customer, Staff, Service
from utils.availability import (
    is_staff_available,
    check_working_hours,
    check_time_conflict,
    check_appointment_date,
    get_total_duration,
    add_minutes,
)

appointment_bp = Blueprint("appointments", __name__, url_prefix="/appointments")

STATUS_OPTIONS = ["pending", "confirmed", "completed", "cancelled", "no_show"]


def _validate_appointment_form(form):
    """Field-level validation only (required fields, formats). The
    deeper availability/conflict checks happen separately, since they
    need actual Service objects looked up from the database first."""
    errors = []

    customer_id = form.get("customer_id")
    staff_id = form.get("staff_id")
    date_raw = (form.get("appointment_date") or "").strip()
    time_raw = (form.get("appointment_time") or "").strip()
    notes = (form.get("notes") or "").strip()
    service_ids = form.getlist("service_ids")

    if not customer_id:
        errors.append("Please select a customer.")
    if not staff_id:
        errors.append("Please select a staff member.")
    if not service_ids:
        errors.append("Please select at least one service.")

    appointment_date = None
    if not date_raw:
        errors.append("Appointment date is required.")
    else:
        try:
            appointment_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
        except ValueError:
            errors.append("Appointment date must be a valid date.")

    appointment_time = None
    if not time_raw:
        errors.append("Appointment time is required.")
    else:
        try:
            appointment_time = datetime.strptime(time_raw, "%H:%M").time()
        except ValueError:
            errors.append("Appointment time must be a valid time.")

    cleaned = {
        "customer_id": int(customer_id) if customer_id else None,
        "staff_id": int(staff_id) if staff_id else None,
        "appointment_date": appointment_date,
        "appointment_time": appointment_time,
        "notes": notes or None,
        "service_ids": [int(sid) for sid in service_ids] if service_ids else [],
    }
    return errors, cleaned


def _run_availability_checks(staff_id, appointment_date, start_time, services, exclude_appointment_id=None):
    """Shared by add_appointment() and reschedule_appointment(). Returns
    a list of error strings (empty if everything checks out)."""
    errors = []
    total_duration = get_total_duration(services)
    end_time = add_minutes(start_time, total_duration)

    ok, reason = check_appointment_date(appointment_date)
    if not ok:
        errors.append(reason)

    ok, reason = is_staff_available(staff_id, appointment_date, start_time)
    if not ok:
        errors.append(reason)
    else:
        ok, reason = check_working_hours(staff_id, appointment_date, start_time, end_time)
        if not ok:
            errors.append(reason)

        ok, reason = check_time_conflict(
            staff_id, appointment_date, start_time, end_time,
            exclude_appointment_id=exclude_appointment_id,
        )
        if not ok:
            errors.append(reason)

    return errors


@appointment_bp.route("/")
def list_appointments():
    status = request.args.get("status") or ""
    q = (request.args.get("q") or "").strip()
    date_filter_raw = (request.args.get("date") or "").strip()

    query = Appointment.query.join(Customer).join(Staff)

    if status in STATUS_OPTIONS:
        query = query.filter(Appointment.status == status)

    if q:
        like = f"%{q}%"
        query = query.filter(
            (Customer.first_name.ilike(like))
            | (Customer.last_name.ilike(like))
            | (Staff.full_name.ilike(like))
        )

    date_filter = None
    if date_filter_raw:
        try:
            date_filter = datetime.strptime(date_filter_raw, "%Y-%m-%d").date()
            query = query.filter(Appointment.appointment_date == date_filter)
        except ValueError:
            flash("Invalid date filter.", "error")

    appointments = query.order_by(
        Appointment.appointment_date.desc(), Appointment.appointment_time.desc()
    ).all()
    return render_template(
        "appointments/list.html",
        appointments=appointments, status=status, q=q,
        date_filter=date_filter_raw,
    )


@appointment_bp.route("/add", methods=["GET", "POST"])
def add_appointment():
    customers = Customer.query.filter_by(status="active").order_by(Customer.last_name).all()
    staff_list = Staff.query.order_by(Staff.full_name).all()
    services = Service.query.filter_by(status="active").order_by(Service.name).all()

    if request.method == "POST":
        errors, data = _validate_appointment_form(request.form)

        selected_services = []
        if not errors:
            selected_services = Service.query.filter(
                Service.service_id.in_(data["service_ids"])
            ).all()
            errors += _run_availability_checks(
                data["staff_id"], data["appointment_date"],
                data["appointment_time"], selected_services,
            )

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "appointments/add.html", form=request.form,
                customers=customers, staff_list=staff_list, services=services,
            )

        appointment = Appointment(
            customer_id=data["customer_id"],
            staff_id=data["staff_id"],
            appointment_date=data["appointment_date"],
            appointment_time=data["appointment_time"],
            notes=data["notes"],
            status="pending",
        )
        db.session.add(appointment)
        db.session.flush()

        for service in selected_services:
            db.session.add(AppointmentService(
                appointment_id=appointment.appointment_id,
                service_id=service.service_id,
                price_at_booking=service.price,
            ))

        db.session.commit()
        flash("Appointment booked successfully.", "success")
        return redirect(url_for("appointments.list_appointments"))

    return render_template(
        "appointments/add.html", form={},
        customers=customers, staff_list=staff_list, services=services,
    )


@appointment_bp.route("/<int:appointment_id>/reschedule", methods=["GET", "POST"])
def reschedule_appointment(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    staff_list = Staff.query.order_by(Staff.full_name).all()
    current_services = [asvc.service for asvc in appointment.appointment_services]

    if request.method == "POST":
        staff_id = request.form.get("staff_id")
        date_raw = (request.form.get("appointment_date") or "").strip()
        time_raw = (request.form.get("appointment_time") or "").strip()

        errors = []
        if not staff_id:
            errors.append("Please select a staff member.")

        appointment_date = None
        if not date_raw:
            errors.append("Appointment date is required.")
        else:
            try:
                appointment_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
            except ValueError:
                errors.append("Appointment date must be a valid date.")

        appointment_time = None
        if not time_raw:
            errors.append("Appointment time is required.")
        else:
            try:
                appointment_time = datetime.strptime(time_raw, "%H:%M").time()
            except ValueError:
                errors.append("Appointment time must be a valid time.")

        if not errors:
            errors += _run_availability_checks(
                int(staff_id), appointment_date, appointment_time,
                current_services, exclude_appointment_id=appointment.appointment_id,
            )

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "appointments/reschedule.html",
                appointment=appointment, staff_list=staff_list, form=request.form,
            )

        appointment.staff_id = int(staff_id)
        appointment.appointment_date = appointment_date
        appointment.appointment_time = appointment_time
        db.session.commit()
        flash("Appointment rescheduled successfully.", "success")
        return redirect(url_for("appointments.list_appointments"))

    return render_template(
        "appointments/reschedule.html",
        appointment=appointment, staff_list=staff_list, form=None,
    )


@appointment_bp.route("/<int:appointment_id>/set-status", methods=["POST"])
def set_status(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    new_status = request.form.get("status")

    if new_status not in STATUS_OPTIONS:
        flash("Invalid status.", "error")
        return redirect(url_for("appointments.list_appointments"))

    appointment.status = new_status
    db.session.commit()
    flash(f"Appointment marked as {new_status.replace('_', ' ')}.", "success")
    return redirect(url_for("appointments.list_appointments"))