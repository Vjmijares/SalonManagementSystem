"""
Laboratory Activity 20 - Update Customer Service History

Pages for viewing the history that utils/history.py records automatically:
  /history/                     all customers' service history (search + filters)
  /history/customer/<id>        one customer's service history with totals
  /history/sync      (POST)     one-time catch-up for payments made before Lab 20

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from datetime import datetime
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.history import CustomerServiceHistory
from models.models import Customer
from utils.history import sync_all_history

history_bp = Blueprint("history", __name__, url_prefix="/history")

STATUSES = ["paid", "pending"]


def _parse_date(raw):
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date() if raw else None
    except ValueError:
        return None


def _totals(rows):
    paid = [r for r in rows if r.payment_status == "paid"]
    return {
        "visits": len(rows),
        "total_paid": sum((r.amount for r in paid), Decimal("0.00")),
        "unpaid": len(rows) - len(paid),
    }


@history_bp.route("/")
def index():
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status") or ""
    date_from_raw = request.args.get("date_from") or ""
    date_to_raw = request.args.get("date_to") or ""
    date_from = _parse_date(date_from_raw)
    date_to = _parse_date(date_to_raw)

    query = CustomerServiceHistory.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            CustomerServiceHistory.customer_name.ilike(like)
            | CustomerServiceHistory.services.ilike(like)
            | CustomerServiceHistory.staff_name.ilike(like)
        )
    if status in STATUSES:
        query = query.filter(CustomerServiceHistory.payment_status == status)
    if date_from:
        query = query.filter(CustomerServiceHistory.service_date >= date_from)
    if date_to:
        query = query.filter(CustomerServiceHistory.service_date <= date_to)

    rows = query.order_by(
        CustomerServiceHistory.service_date.desc(),
        CustomerServiceHistory.history_id.desc(),
    ).all()

    return render_template(
        "history/index.html",
        rows=rows, totals=_totals(rows), statuses=STATUSES,
        q=q, status=status, date_from=date_from_raw, date_to=date_to_raw,
    )


@history_bp.route("/customer/<int:customer_id>")
def customer_history(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    rows = (
        CustomerServiceHistory.query.filter_by(customer_id=customer_id)
        .order_by(CustomerServiceHistory.service_date.desc(), CustomerServiceHistory.history_id.desc())
        .all()
    )
    return render_template(
        "history/customer.html",
        customer=customer, rows=rows, totals=_totals(rows),
        last_visit=rows[0].service_date if rows else None,
    )


@history_bp.route("/sync", methods=["POST"])
def sync():
    count = sync_all_history()
    if count is None:
        flash("History table not found. Run database/lab20_customer_service_history.sql first.", "error")
    else:
        flash(f"Customer history synced for {count} appointment(s).", "success")
    return redirect(url_for("history.index"))
