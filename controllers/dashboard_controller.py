"""
Laboratory Activity 26 - Develop Salon Management Dashboard

One page with the salon's current information:
  - Customers, today's appointments, today's sales
  - Today's appointment schedule
  - Popular services
  - Staff performance
  - Revenue summary (today, this week, this month, all time)

Numbers follow the same rules as the Reports module (Labs 21-25):
sales / revenue = amounts actually PAID, dated by the appointment date.
"""
from datetime import date, timedelta
from decimal import Decimal
from flask import Blueprint, render_template
from sqlalchemy import func
from models.database import db
from models.models import (
    Appointment, AppointmentService, Customer, Payment, Service,
    ServiceTransaction, Staff,
)

dashboard_bp = Blueprint("dashboard", __name__)


def _paid_revenue(date_from=None, date_to=None):
    """(total paid, number of paid payments) for appointments in the period."""
    q = (
        db.session.query(func.coalesce(func.sum(Payment.total_amount), 0), func.count(Payment.payment_id))
        .join(Appointment, Appointment.appointment_id == Payment.appointment_id)
        .filter(Payment.payment_status == "paid")
    )
    if date_from:
        q = q.filter(Appointment.appointment_date >= date_from)
    if date_to:
        q = q.filter(Appointment.appointment_date <= date_to)
    total, count = q.one()
    return Decimal(str(total)), count


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
def index():
    today = date.today()
    week_start = today - timedelta(days=today.weekday())        # Monday
    month_start = today.replace(day=1)
    paid_ids = db.session.query(Payment.appointment_id).filter(Payment.payment_status == "paid")

    # ---- Top cards ------------------------------------------------------
    todays = (
        Appointment.query.filter(Appointment.appointment_date == today)
        .order_by(Appointment.appointment_time, Appointment.appointment_id)
        .all()
    )
    sales_today, paid_today = _paid_revenue(today, today)
    cards = {
        "customers": Customer.query.count(),
        "new_customers": Customer.query.filter(Customer.date_registered >= month_start).count(),
        "appointments_today": len(todays),
        "completed_today": sum(1 for a in todays if a.status == "completed"),
        "sales_today": sales_today,
        "paid_today": paid_today,
    }

    # ---- Today's appointment schedule ------------------------------------
    schedule = [
        {
            "number": f"APT-{a.appointment_id:05d}",
            "time": a.appointment_time.strftime("%I:%M %p").lstrip("0"),
            "customer": f"{a.customer.first_name} {a.customer.last_name}",
            "services": ", ".join(s.service.name for s in a.appointment_services) or "-",
            "staff": a.staff.full_name if a.staff else "-",
            "status": a.status,
        }
        for a in todays
    ]

    # ---- Popular services (paid appointments, all time) ------------------
    times_sold = func.count(AppointmentService.appointment_service_id)
    popular_rows = (
        db.session.query(Service.name, times_sold, func.coalesce(func.sum(AppointmentService.price_at_booking), 0))
        .join(AppointmentService, AppointmentService.service_id == Service.service_id)
        .filter(AppointmentService.appointment_id.in_(paid_ids))
        .group_by(Service.service_id, Service.name)
        .order_by(times_sold.desc(), Service.name)
        .limit(5)
        .all()
    )
    top_count = popular_rows[0][1] if popular_rows else 0
    popular = [
        {"name": n, "count": c, "revenue": Decimal(str(r)), "bar": (c * 100 / top_count) if top_count else 0}
        for n, c, r in popular_rows
    ]

    # ---- Staff performance (all time, top 5 by revenue) -----------------
    revenue_by_staff = dict(
        db.session.query(Appointment.staff_id, func.coalesce(func.sum(Payment.total_amount), 0))
        .join(Payment, Payment.appointment_id == Appointment.appointment_id)
        .filter(Payment.payment_status == "paid")
        .group_by(Appointment.staff_id).all()
    )
    services_by_staff = dict(
        db.session.query(ServiceTransaction.staff_id, func.count(ServiceTransaction.transaction_id))
        .filter(ServiceTransaction.status == "completed")
        .group_by(ServiceTransaction.staff_id).all()
    )
    today_by_staff = {}
    for a in todays:
        today_by_staff[a.staff_id] = today_by_staff.get(a.staff_id, 0) + 1

    staff_rows = sorted(
        (
            {
                "name": s.full_name,
                "services": services_by_staff.get(s.staff_id, 0),
                "revenue": Decimal(str(revenue_by_staff.get(s.staff_id, 0))),
                "today": today_by_staff.get(s.staff_id, 0),
            }
            for s in Staff.query.all()
        ),
        key=lambda r: (-r["revenue"], -r["services"], r["name"]),
    )[:5]

    # ---- Revenue summary -------------------------------------------------
    revenue = []
    for label, start in [("Today", today), ("This week", week_start), ("This month", month_start), ("All time", None)]:
        total, count = _paid_revenue(start, today if start else None)
        revenue.append({"label": label, "total": total, "count": count})

    last7 = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        total, _ = _paid_revenue(d, d)
        last7.append({"day": d.strftime("%a %d"), "total": total})
    peak = max((x["total"] for x in last7), default=Decimal("0"))
    for x in last7:
        x["bar"] = (x["total"] * 100 / peak) if peak else 0

    # completed but not yet paid -> needs billing
    unpaid = Appointment.query.filter(
        Appointment.status == "completed", ~Appointment.appointment_id.in_(paid_ids)
    ).count()

    return render_template(
        "dashboard.html",
        today=today,
        cards=cards,
        schedule=schedule,
        popular=popular,
        staff_rows=staff_rows,
        revenue=revenue,
        last7=last7,
        unpaid=unpaid,
    )