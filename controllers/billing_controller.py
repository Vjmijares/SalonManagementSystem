"""
Billing controller.

Laboratory Activity 16 - Develop Automatic Service Charge Calculation

Shows the bill for an appointment: each service's price, the subtotal, an
optional discount, optional additional charges, and the total amount due.
Nothing is saved here - recording the payment is Laboratory Activity 17.

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request
from models.models import Appointment, Payment
from utils.billing import calculate_bill

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")

BILLABLE = ("pending", "confirmed", "completed")


def _read_amount(raw, label, errors, maximum=None):
    """Turn a form value into a Decimal. Blank means 0. Anything invalid
    (text, negative, NaN, too large) adds an error and counts as 0."""
    raw = (raw or "").strip()
    if not raw:
        return Decimal("0")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        errors.append(f"{label} must be a number.")
        return Decimal("0")
    if not value.is_finite() or value < 0:
        errors.append(f"{label} can't be negative.")
        return Decimal("0")
    if maximum is not None and value > maximum:
        errors.append(f"{label} can't be more than {maximum}.")
        return Decimal("0")
    return value


@billing_bp.route("/")
def index():
    appointments = (
        Appointment.query.filter(Appointment.status.in_(BILLABLE))
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )
    has_payment = {p.appointment_id for p in Payment.query.all()}

    rows = []
    for a in appointments:
        bill = calculate_bill([l.price_at_booking for l in a.appointment_services])
        rows.append({
            "appointment": a,
            "subtotal": bill["subtotal"],
            "has_payment": a.appointment_id in has_payment,
        })
    return render_template("billing/index.html", rows=rows)


@billing_bp.route("/<int:appointment_id>")
def bill(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    errors = []
    rate_raw = request.args.get("discount_rate", "")
    extra_raw = request.args.get("additional_charge", "")
    extra_label = (request.args.get("additional_label") or "").strip()

    rate = _read_amount(rate_raw, "Discount rate", errors, maximum=Decimal("100"))
    extra = _read_amount(extra_raw, "Additional charge", errors)

    links = appointment.appointment_services
    bill_data = calculate_bill([l.price_at_booking for l in links], rate, extra)

    return render_template(
        "billing/bill.html",
        appointment=appointment,
        links=links,
        bill=bill_data,
        errors=errors,
        rate_raw=rate_raw,
        extra_raw=extra_raw,
        extra_label=extra_label,
        has_payment=Payment.query.filter_by(appointment_id=appointment_id).first() is not None,
    )
