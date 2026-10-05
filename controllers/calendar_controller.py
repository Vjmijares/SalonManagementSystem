"""
Appointment Calendar controller.

Laboratory Activity 13 - Develop Appointment Calendar

Shows appointments in a day or week grid, filtered by staff, customer,
or service. This is a NEW file with its own blueprint, so none of your
existing controllers need to be overwritten.
"""
from datetime import datetime, timedelta, date as date_type
from flask import Blueprint, render_template, request
from models.models import Appointment, AppointmentService, Customer, Staff, Service

calendar_bp = Blueprint("calendar", __name__, url_prefix="/calendar")

START_HOUR = 8    # first row of the grid (08:00)
END_HOUR = 20     # last row of the grid (20:00)


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@calendar_bp.route("/")
def view_calendar():
    view = request.args.get("view", "week")
    if view not in ("day", "week"):
        view = "week"

    try:
        current = datetime.strptime(request.args.get("date", ""), "%Y-%m-%d").date()
    except ValueError:
        current = date_type.today()

    staff_id = _to_int(request.args.get("staff_id"))
    customer_id = _to_int(request.args.get("customer_id"))
    service_id = _to_int(request.args.get("service_id"))

    # Work out the range of days to show and how far Prev/Next jump.
    if view == "day":
        start = end = current
        step = 1
    else:
        start = current - timedelta(days=current.weekday())  # Monday
        end = start + timedelta(days=6)
        step = 7
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]

    query = Appointment.query.filter(
        Appointment.appointment_date >= start,
        Appointment.appointment_date <= end,
    )
    if staff_id:
        query = query.filter(Appointment.staff_id == staff_id)
    if customer_id:
        query = query.filter(Appointment.customer_id == customer_id)
    if service_id:
        query = query.join(AppointmentService).filter(
            AppointmentService.service_id == service_id
        )
    appointments = query.order_by(Appointment.appointment_time).all()

    # Build one row per hour, one cell per day. An appointment lands in the
    # row of its start hour (early/late ones are clamped into the first/last row).
    rows = []
    for hour in range(START_HOUR, END_HOUR + 1):
        cells = []
        for day in days:
            cells.append([
                a for a in appointments
                if a.appointment_date == day
                and min(max(a.appointment_time.hour, START_HOUR), END_HOUR) == hour
            ])
        rows.append({"label": f"{hour:02d}:00", "cells": cells})

    return render_template(
        "calendar/index.html",
        view=view,
        current=current,
        days=days,
        rows=rows,
        today=date_type.today(),
        prev_date=current - timedelta(days=step),
        next_date=current + timedelta(days=step),
        staff_id=staff_id,
        customer_id=customer_id,
        service_id=service_id,
        staff_list=Staff.query.order_by(Staff.full_name).all(),
        customers=Customer.query.order_by(Customer.last_name).all(),
        services=Service.query.order_by(Service.name).all(),
        total=len(appointments),
    )
