"""
Laboratory Activity 21 - Develop Daily Appointment Report
Laboratory Activity 22 - Develop Service Sales Report
Laboratory Activity 23 - Develop Staff Performance Report
Laboratory Activity 24 - Develop Customer Report
Laboratory Activity 25 - Develop Revenue Report

  /reports/daily?date=YYYY-MM-DD&staff_id=&status=
      Appointments for one date: number, customer, service, staff, time, status

  /reports/sales?date_from=&date_to=&category_id=
      Which services generate the most revenue: transactions and revenue
      per service, counted only for appointments that have been PAID.

  /reports/staff?date_from=&date_to=
      Per staff member: services performed, revenue generated, completed,
      cancelled and no-show appointments.

  /reports/customers?date_from=&date_to=&sort=
      New customers, returning customers, most frequent customers,
      customer spending, with a link to each customer's service history.

  /reports/revenue?date_from=&date_to=&group=daily|weekly|monthly
      Financial summary: daily / weekly / monthly revenue, and revenue by
      service, by staff and by payment method.

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from datetime import date, datetime, timedelta
from decimal import Decimal
from flask import Blueprint, render_template, request
from sqlalchemy import func
from models.database import db
from models.models import (
    Appointment, AppointmentService, Payment, Service, ServiceCategory,
    ServiceTransaction, Staff, Customer,
)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


def _parse_date(raw):
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date() if raw else date.today()
    except ValueError:
        return date.today()


def appointment_number(appointment):
    return f"APT-{appointment.appointment_id:05d}"


@reports_bp.route("/")
@reports_bp.route("/daily")
def daily():
    report_date = _parse_date(request.args.get("date"))
    staff_raw = request.args.get("staff_id") or ""
    status = request.args.get("status") or ""

    query = Appointment.query.filter(Appointment.appointment_date == report_date)
    if staff_raw.isdigit():
        query = query.filter(Appointment.staff_id == int(staff_raw))

    # Status counts are for the whole day (before the status filter),
    # so the summary always shows the full picture of that date.
    day_appointments = query.order_by(Appointment.appointment_time, Appointment.appointment_id).all()

    counts = {}
    for a in day_appointments:
        counts[a.status] = counts.get(a.status, 0) + 1

    rows = [a for a in day_appointments if not status or a.status == status]

    return render_template(
        "reports/daily.html",
        active_tab="daily",
        rows=[
            {
                "number": appointment_number(a),
                "customer": f"{a.customer.first_name} {a.customer.last_name}",
                "services": ", ".join(s.service.name for s in a.appointment_services) or "-",
                "staff": a.staff.full_name if a.staff else "-",
                "time": a.appointment_time.strftime("%I:%M %p").lstrip("0"),
                "status": a.status,
            }
            for a in rows
        ],
        report_date=report_date,
        prev_date=report_date - timedelta(days=1),
        next_date=report_date + timedelta(days=1),
        today=date.today(),
        total=len(day_appointments),
        counts=sorted(counts.items()),
        staff_list=Staff.query.order_by(Staff.full_name).all(),
        staff_id=staff_raw,
        status=status,
        generated_at=datetime.now(),
    )


# ---- Laboratory Activity 22 - Service Sales Report ----------------------

def _optional_date(raw):
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date() if raw else None
    except ValueError:
        return None


def _shares_to_100(amounts, total):
    """Percent shares rounded to 0.1% that always add up to exactly 100.0%
    (largest-remainder method), so the printed column never shows 100.1%."""
    if not total:
        return [Decimal("0.0") for _ in amounts]
    exact = [a * 1000 / total for a in amounts]          # in tenths of a percent
    tenths = [int(x) for x in exact]                       # round everything down
    leftover = 1000 - sum(tenths)
    # give the leftover tenths to the rows that lost the most when rounding down
    order = sorted(range(len(exact)), key=lambda i: exact[i] - tenths[i], reverse=True)
    for i in order[:leftover]:
        tenths[i] += 1
    return [Decimal(t) / 10 for t in tenths]


@reports_bp.route("/sales")
def sales():
    date_from_raw = request.args.get("date_from") or ""
    date_to_raw = request.args.get("date_to") or ""
    category_raw = request.args.get("category_id") or ""
    date_from = _optional_date(date_from_raw)
    date_to = _optional_date(date_to_raw)

    # An appointment counts as a sale once it has a PAID payment.
    paid_appointments = (
        db.session.query(Payment.appointment_id)
        .filter(Payment.payment_status == "paid")
    )

    transactions = func.count(AppointmentService.appointment_service_id)
    revenue = func.coalesce(func.sum(AppointmentService.price_at_booking), 0)

    query = (
        db.session.query(
            Service.name.label("service"),
            ServiceCategory.name.label("category"),
            transactions.label("transactions"),
            revenue.label("revenue"),
        )
        .join(AppointmentService, AppointmentService.service_id == Service.service_id)
        .join(Appointment, Appointment.appointment_id == AppointmentService.appointment_id)
        .outerjoin(ServiceCategory, ServiceCategory.category_id == Service.category_id)
        .filter(Appointment.appointment_id.in_(paid_appointments))
    )
    if date_from:
        query = query.filter(Appointment.appointment_date >= date_from)
    if date_to:
        query = query.filter(Appointment.appointment_date <= date_to)
    if category_raw.isdigit():
        query = query.filter(Service.category_id == int(category_raw))

    results = (
        query.group_by(Service.service_id, Service.name, ServiceCategory.name)
        .order_by(revenue.desc(), transactions.desc(), Service.name)
        .all()
    )

    total_revenue = sum((Decimal(str(r.revenue)) for r in results), Decimal("0"))
    total_transactions = sum(r.transactions for r in results)

    amounts = [Decimal(str(r.revenue)) for r in results]
    shares = _shares_to_100(amounts, total_revenue)

    rows = []
    for rank, (r, amount, share) in enumerate(zip(results, amounts, shares), start=1):
        rows.append({
            "rank": rank,
            "service": r.service,
            "category": r.category or "-",
            "transactions": r.transactions,
            "revenue": amount,
            "share": share,
        })

    return render_template(
        "reports/sales.html",
        active_tab="sales",
        rows=rows,
        total_revenue=total_revenue,
        total_transactions=total_transactions,
        top=rows[0] if rows else None,
        categories=ServiceCategory.query.order_by(ServiceCategory.name).all(),
        category_id=category_raw,
        date_from=date_from_raw,
        date_to=date_to_raw,
        period=(date_from, date_to),
        generated_at=datetime.now(),
    )


# ---- Laboratory Activity 23 - Staff Performance Report ------------------

def _status_key(status):
    """'no-show', 'No Show' and 'no_show' all count as the same status."""
    return (status or "").strip().lower().replace("-", "_").replace(" ", "_")


@reports_bp.route("/staff")
def staff_performance():
    date_from_raw = request.args.get("date_from") or ""
    date_to_raw = request.args.get("date_to") or ""
    date_from = _optional_date(date_from_raw)
    date_to = _optional_date(date_to_raw)

    def in_period(query):
        if date_from:
            query = query.filter(Appointment.appointment_date >= date_from)
        if date_to:
            query = query.filter(Appointment.appointment_date <= date_to)
        return query

    # Appointments per staff member, by status
    status_counts = in_period(
        db.session.query(Appointment.staff_id, Appointment.status, func.count(Appointment.appointment_id))
    ).group_by(Appointment.staff_id, Appointment.status).all()

    # Services performed = service transactions this staff member completed (Lab 14)
    performed = dict(in_period(
        db.session.query(ServiceTransaction.staff_id, func.count(ServiceTransaction.transaction_id))
        .join(Appointment, Appointment.appointment_id == ServiceTransaction.appointment_id)
        .filter(ServiceTransaction.status == "completed")
    ).group_by(ServiceTransaction.staff_id).all())

    # Revenue generated = booked prices of services in this staff member's PAID appointments
    # (same rule as the Service Sales Report, so the two reports agree)
    paid_appointments = db.session.query(Payment.appointment_id).filter(Payment.payment_status == "paid")
    revenue = dict(in_period(
        db.session.query(Appointment.staff_id, func.coalesce(func.sum(AppointmentService.price_at_booking), 0))
        .join(AppointmentService, AppointmentService.appointment_id == Appointment.appointment_id)
        .filter(Appointment.appointment_id.in_(paid_appointments))
    ).group_by(Appointment.staff_id).all())

    stats = {}
    for staff_id, status, n in status_counts:
        s = stats.setdefault(staff_id, {"total": 0, "completed": 0, "cancelled": 0, "no_show": 0})
        s["total"] += n
        key = _status_key(status)
        if key in s:
            s[key] += n

    rows = []
    for member in Staff.query.order_by(Staff.full_name).all():
        s = stats.get(member.staff_id, {"total": 0, "completed": 0, "cancelled": 0, "no_show": 0})
        rows.append({
            "name": member.full_name,
            "specialization": getattr(member, "specialization", None) or "-",
            "services": performed.get(member.staff_id, 0),
            "revenue": Decimal(str(revenue.get(member.staff_id, 0))),
            "appointments": s["total"],
            "completed": s["completed"],
            "cancelled": s["cancelled"],
            "no_show": s["no_show"],
            "rate": (Decimal(s["completed"]) * 100 / s["total"]) if s["total"] else None,
        })

    rows.sort(key=lambda r: (-r["revenue"], -r["services"], -r["completed"], r["name"]))
    for rank, r in enumerate(rows, start=1):
        r["rank"] = rank

    totals = {k: sum(r[k] for r in rows) for k in ("services", "appointments", "completed", "cancelled", "no_show")}
    totals["revenue"] = sum((r["revenue"] for r in rows), Decimal("0"))
    top = rows[0] if rows and (rows[0]["revenue"] or rows[0]["services"]) else None

    return render_template(
        "reports/staff.html",
        active_tab="staff",
        rows=rows,
        totals=totals,
        top=top,
        date_from=date_from_raw,
        date_to=date_to_raw,
        period=(date_from, date_to),
        generated_at=datetime.now(),
    )


# ---- Laboratory Activity 24 - Customer Report ---------------------------

@reports_bp.route("/customers")
def customers():
    date_from_raw = request.args.get("date_from") or ""
    date_to_raw = request.args.get("date_to") or ""
    sort = request.args.get("sort") if request.args.get("sort") in ("visits", "spending", "recent") else "visits"
    date_from = _optional_date(date_from_raw)
    date_to = _optional_date(date_to_raw)

    def in_period(d):
        return (not date_from or d >= date_from) and (not date_to or d <= date_to)

    # A visit = a completed appointment (service finished in Processing).
    visits_by_customer = {}
    for customer_id, visit_date, status in db.session.query(
        Appointment.customer_id, Appointment.appointment_date, Appointment.status
    ).all():
        if _status_key(status) == "completed":
            visits_by_customer.setdefault(customer_id, []).append(visit_date)

    # Spending = what the customer actually paid (total after discount/charges).
    spent_by_customer = {}
    for customer_id, visit_date, amount in (
        db.session.query(Appointment.customer_id, Appointment.appointment_date, Payment.total_amount)
        .join(Payment, Payment.appointment_id == Appointment.appointment_id)
        .filter(Payment.payment_status == "paid")
        .all()
    ):
        if in_period(visit_date):
            spent_by_customer[customer_id] = spent_by_customer.get(customer_id, Decimal("0")) + Decimal(str(amount))

    rows, no_visits, registrations = [], 0, 0
    for c in Customer.query.all():
        registered = c.date_registered.date() if c.date_registered else None
        if registered and in_period(registered):
            registrations += 1

        all_visits = sorted(visits_by_customer.get(c.customer_id, []))
        period_visits = [d for d in all_visits if in_period(d)]
        if not period_visits:
            no_visits += 1
            continue

        # Returning = has at least one earlier visit before their latest visit
        # in this period. New = this period holds their very first visit only.
        visits_so_far = [d for d in all_visits if not date_to or d <= date_to]
        kind = "Returning" if len(visits_so_far) >= 2 else "New"
        spent = spent_by_customer.get(c.customer_id, Decimal("0"))

        rows.append({
            "customer_id": c.customer_id,
            "name": f"{c.first_name} {c.last_name}",
            "contact": c.contact_number or "-",
            "kind": kind,
            "visits": len(period_visits),
            "lifetime_visits": len(all_visits),
            "spent": spent,
            "average": (spent / len(period_visits)) if period_visits else Decimal("0"),
            "first_visit": all_visits[0],
            "last_visit": period_visits[-1],
        })

    if sort == "spending":
        rows.sort(key=lambda r: (-r["spent"], -r["visits"], r["name"].lower()))
    elif sort == "recent":
        rows.sort(key=lambda r: (r["last_visit"], r["visits"]), reverse=True)
    else:
        rows.sort(key=lambda r: (-r["visits"], -r["spent"], r["name"].lower()))
    for rank, r in enumerate(rows, start=1):
        r["rank"] = rank

    total_spent = sum((r["spent"] for r in rows), Decimal("0"))
    total_visits = sum(r["visits"] for r in rows)
    # Only name a "most frequent" customer once someone has actually come back.
    most_frequent = max(rows, key=lambda r: (r["visits"], r["spent"])) if rows else None
    if most_frequent and most_frequent["visits"] < 2:
        most_frequent = None
    top_spender = max(rows, key=lambda r: (r["spent"], r["visits"])) if rows else None

    return render_template(
        "reports/customers.html",
        active_tab="customers",
        rows=rows,
        summary={
            "served": len(rows),
            "new": sum(1 for r in rows if r["kind"] == "New"),
            "returning": sum(1 for r in rows if r["kind"] == "Returning"),
            "registrations": registrations,
            "no_visits": no_visits,
            "visits": total_visits,
            "spent": total_spent,
            "average": (total_spent / len(rows)) if rows else Decimal("0"),
        },
        most_frequent=most_frequent,
        top_spender=top_spender,
        sort=sort,
        date_from=date_from_raw,
        date_to=date_to_raw,
        period=(date_from, date_to),
        generated_at=datetime.now(),
    )


# ---- Laboratory Activity 25 - Revenue Report ----------------------------

METHOD_NAMES = {
    "cash": "Cash",
    "debit_card": "Debit Card",
    "credit_card": "Credit Card",
    "e_wallet": "E-wallet",
}


def _split_amount(total, weights):
    """Split a peso amount across weights to the exact centavo (largest
    remainder), so the parts always add back up to the total."""
    if not weights:
        return []
    cents = int((Decimal(total) * 100).to_integral_value())
    weights = [Decimal(w) for w in weights]
    weight_sum = sum(weights)
    if weight_sum <= 0:
        weights, weight_sum = [Decimal(1)] * len(weights), Decimal(len(weights))
    exact = [Decimal(cents) * w / weight_sum for w in weights]
    parts = [int(x) for x in exact]
    order = sorted(range(len(exact)), key=lambda i: exact[i] - parts[i], reverse=True)
    for i in order[:cents - sum(parts)]:
        parts[i] += 1
    return [Decimal(p) / 100 for p in parts]


def _breakdown(totals, counts):
    """Turn {name: revenue} into ranked rows with shares adding to 100.0%."""
    items = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    grand = sum(totals.values(), Decimal("0"))
    shares = _shares_to_100([v for _, v in items], grand)
    return [
        {"name": name, "transactions": counts.get(name, 0), "revenue": value, "share": share}
        for (name, value), share in zip(items, shares)
    ]


@reports_bp.route("/revenue")
def revenue():
    date_from_raw = request.args.get("date_from") or ""
    date_to_raw = request.args.get("date_to") or ""
    group = request.args.get("group") if request.args.get("group") in ("daily", "weekly", "monthly") else "daily"
    date_from = _optional_date(date_from_raw)
    date_to = _optional_date(date_to_raw)

    query = (
        db.session.query(Payment, Appointment)
        .join(Appointment, Appointment.appointment_id == Payment.appointment_id)
        .filter(Payment.payment_status == "paid")
    )
    if date_from:
        query = query.filter(Appointment.appointment_date >= date_from)
    if date_to:
        query = query.filter(Appointment.appointment_date <= date_to)
    paid = query.order_by(Appointment.appointment_date, Payment.payment_id).all()

    periods, by_service, by_staff, by_method = {}, {}, {}, {}
    service_count, staff_count, method_count = {}, {}, {}
    total = gross = discounts = Decimal("0")

    for payment, appt in paid:
        amount = Decimal(str(payment.total_amount))
        total += amount
        gross += Decimal(str(payment.subtotal))
        discounts += Decimal(str(payment.discount or 0))

        # Daily / weekly / monthly
        d = appt.appointment_date
        if group == "monthly":
            key = (d.year, d.month, 1)
            label = d.strftime("%B %Y")
        elif group == "weekly":
            monday = d - timedelta(days=d.weekday())
            sunday = monday + timedelta(days=6)
            key = (monday.year, monday.month, monday.day)
            label = f"{monday.strftime('%b %d')} \u2013 {sunday.strftime('%b %d, %Y')}"
        else:
            key = (d.year, d.month, d.day)
            label = d.strftime("%a, %b %d, %Y")
        row = periods.setdefault(key, {"label": label, "transactions": 0, "revenue": Decimal("0")})
        row["transactions"] += 1
        row["revenue"] += amount

        # By staff
        staff_name = appt.staff.full_name if appt.staff else "Unassigned"
        by_staff[staff_name] = by_staff.get(staff_name, Decimal("0")) + amount
        staff_count[staff_name] = staff_count.get(staff_name, 0) + 1

        # By payment method
        method = METHOD_NAMES.get(payment.payment_method, (payment.payment_method or "-").replace("_", " ").title())
        by_method[method] = by_method.get(method, Decimal("0")) + amount
        method_count[method] = method_count.get(method, 0) + 1

        # By service: the amount actually paid is shared across the
        # appointment's services in proportion to their booked prices,
        # so discounts and extra charges are included and totals match.
        links = appt.appointment_services
        for link, part in zip(links, _split_amount(amount, [l.price_at_booking for l in links])):
            name = link.service.name if link.service else "Unknown service"
            by_service[name] = by_service.get(name, Decimal("0")) + part
            service_count[name] = service_count.get(name, 0) + 1

    period_rows = [periods[k] for k in sorted(periods)]
    peak = max((r["revenue"] for r in period_rows), default=Decimal("0"))
    for r in period_rows:
        r["bar"] = (r["revenue"] / peak * 100) if peak else Decimal("0")

    return render_template(
        "reports/revenue.html",
        active_tab="revenue",
        group=group,
        period_rows=period_rows,
        best_period=max(period_rows, key=lambda r: r["revenue"]) if period_rows else None,
        services=_breakdown(by_service, service_count),
        staff=_breakdown(by_staff, staff_count),
        methods=_breakdown(by_method, method_count),
        summary={
            "total": total,
            "gross": gross,
            "discounts": discounts,
            "extras": total - (gross - discounts),
            "transactions": len(paid),
            "average": (total / len(paid)) if paid else Decimal("0"),
        },
        date_from=date_from_raw,
        date_to=date_to_raw,
        period=(date_from, date_to),
        generated_at=datetime.now(),
    )