"""
Billing controller.

Laboratory Activity 16 - Develop Automatic Service Charge Calculation
Laboratory Activity 33 - Integrate Service and Payment

Workflow (Lab 33):  Completed Service -> Calculate Bill -> Payment -> Receipt

The bill is now built from the SERVICE TRANSACTIONS: every service that is
marked completed in Service Processing appears on the customer's bill
automatically, at the price locked in when it was booked. Services that are
still in progress or not started are listed separately and are not charged.

    Subtotal     = sum of the completed services' prices
    Discount     = Subtotal x Discount Rate
    Total Amount = Subtotal - Discount + Additional Charges

A payment can be recorded once every service is completed (the appointment
is then "completed" - Lab 32). After payment the bill links to the receipt.
"""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request
from models.models import Appointment, Payment, Receipt, ServiceTransaction
from utils.billing import calculate_bill

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")

# Appointments that have (or are getting) services done
BILLABLE = ("confirmed", "in_service", "completed")

STEPS = [
    ("service", "Completed Service"),
    ("bill", "Calculate Bill"),
    ("payment", "Payment"),
    ("receipt", "Receipt"),
]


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


def billed_services(appointment):
    """Split the appointment's services into (completed, not_done).
    completed = list of (link, transaction) that go on the bill."""
    done = {
        t.service_id: t
        for t in ServiceTransaction.query.filter_by(
            appointment_id=appointment.appointment_id, status="completed"
        ).all()
    }
    completed, not_done = [], []
    for link in appointment.appointment_services:
        if link.service_id in done:
            completed.append((link, done[link.service_id]))
        else:
            not_done.append(link)
    return completed, not_done


def _paid_payment(appointment_id):
    return (
        Payment.query.filter_by(appointment_id=appointment_id, payment_status="paid")
        .order_by(Payment.payment_id.desc())
        .first()
    )


@billing_bp.route("/")
def index():
    appointments = (
        Appointment.query.filter(Appointment.status.in_(BILLABLE))
        .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
        .all()
    )

    to_pay, in_progress, paid = [], [], []
    for a in appointments:
        completed, not_done = billed_services(a)
        bill = calculate_bill([link.price_at_booking for link, _ in completed])
        payment = _paid_payment(a.appointment_id)
        row = {
            "appointment": a,
            "done": len(completed),
            "booked": len(a.appointment_services),
            "subtotal": bill["subtotal"],
            "payment": payment,
        }
        if payment:
            paid.append(row)
        elif a.status == "completed":
            to_pay.append(row)
        else:
            in_progress.append(row)

    return render_template("billing/index.html", to_pay=to_pay, in_progress=in_progress, paid=paid)


@billing_bp.route("/<int:appointment_id>")
def bill(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)

    errors = []
    rate_raw = request.args.get("discount_rate", "")
    extra_raw = request.args.get("additional_charge", "")
    extra_label = (request.args.get("additional_label") or "").strip()

    rate = _read_amount(rate_raw, "Discount rate", errors, maximum=Decimal("100"))
    extra = _read_amount(extra_raw, "Additional charge", errors)

    completed, not_done = billed_services(appointment)
    bill_data = calculate_bill([link.price_at_booking for link, _ in completed], rate, extra)

    payment = _paid_payment(appointment_id)
    receipt = Receipt.query.filter_by(payment_id=payment.payment_id).first() if payment else None
    ready_to_pay = appointment.status == "completed" and not not_done and completed and payment is None

    # Which workflow step are we on?
    if payment:
        current_step = 3                      # paid -> receipt
    elif ready_to_pay:
        current_step = 2                      # bill ready -> take payment
    elif completed:
        current_step = 1                      # some services done, bill is building up
    else:
        current_step = 0                      # waiting for the first completed service

    return render_template(
        "billing/bill.html",
        appointment=appointment,
        completed=completed,
        not_done=not_done,
        bill=bill_data,
        errors=errors,
        rate_raw=rate_raw,
        extra_raw=extra_raw,
        extra_label=extra_label,
        payment=payment,
        receipt=receipt,
        ready_to_pay=ready_to_pay,
        steps=STEPS,
        current_step=current_step,
    )