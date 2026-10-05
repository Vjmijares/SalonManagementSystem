"""
Payment controller.

Laboratory Activity 17 - Develop Payment Processing
Laboratory Activity 18 - Develop Payment Validation
Laboratory Activity 19 - Generate Official Receipt (redirects to the receipt after payment)

REPLACE your existing controllers/payments_controller.py with this whole
file. It keeps everything from Lab 17 and adds the validation rules:

  1. Amount paid must not be negative.
  2. Amount paid must be sufficient (cover the amount due).
  3. Payment method must be selected.
  4. The appointment must exist.
  5. Services must be completed before final billing (business rule).

Every rule is enforced on the server, so it still holds if someone edits the
page in their browser.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError, DataError
from models.database import db
from models.models import Appointment, Payment
from utils.billing import calculate_bill, money

payments_bp = Blueprint("payments", __name__, url_prefix="/payments")

# Business rule from the WBS: "Service must be completed before final billing,
# if required by the business rule." True = a payment can only be recorded once
# the appointment is completed. Set to False to allow paying beforehand.
REQUIRE_COMPLETED_SERVICE = True

# Sanity limits, so a typo like an extra zero (or ten) can't be saved.
MAX_PAYMENT = Decimal("1000000")
MAX_ADDITIONAL = Decimal("100000")

PAYMENT_METHODS = [
    ("cash", "Cash"),
    ("debit_card", "Debit Card"),
    ("credit_card", "Credit Card"),
    ("e_wallet", "E-wallet"),
]
METHOD_LABELS = dict(PAYMENT_METHODS)

BILLABLE = ("pending", "confirmed", "completed")


def _peso(value):
    return f"\u20b1{value:,.2f}"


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
        errors.append(f"{label} must be zero or more.")
        return Decimal("0")
    if maximum is not None and value > maximum:
        errors.append(f"{label} can't be more than {maximum:,}.")
        return Decimal("0")
    return value


def _blocked_reason(appointment):
    """Why this appointment can't take a payment right now (or None)."""
    if appointment.status not in BILLABLE:
        return f"This appointment is {appointment.status.replace('_', ' ')}, so it can't be paid."
    if not appointment.appointment_services:
        return "This appointment has no services to bill."
    if Payment.query.filter_by(appointment_id=appointment.appointment_id, payment_status="paid").first():
        return "This appointment has already been paid."
    if REQUIRE_COMPLETED_SERVICE and appointment.status != "completed":
        return (
            "The services must be completed before final billing. "
            "Finish them in Service Processing first."
        )
    return None


@payments_bp.route("/")
def index():
    payments = Payment.query.order_by(Payment.payment_date.desc(), Payment.payment_id.desc()).all()
    return render_template("payments/index.html", payments=payments, method_labels=METHOD_LABELS)


@payments_bp.route("/new/<int:appointment_id>", methods=["GET", "POST"])
def new_payment(appointment_id):
    # Rule 4: the appointment must exist.
    appointment = Appointment.query.get(appointment_id)
    if appointment is None:
        flash("That appointment doesn't exist, so no payment can be recorded for it.", "error")
        return redirect(url_for("billing.index"))

    blocked = _blocked_reason(appointment)

    # Discount and additional charge arrive in the link from the bill page,
    # and are carried through the form as hidden fields.
    source = request.form if request.method == "POST" else request.args
    rate_raw = (source.get("discount_rate") or "").strip()
    extra_raw = (source.get("additional_charge") or "").strip()

    errors = []
    rate = _read_amount(rate_raw, "Discount rate", errors, maximum=Decimal("100"))
    extra = _read_amount(extra_raw, "Additional charge", errors, maximum=MAX_ADDITIONAL)

    links = appointment.appointment_services
    bill = calculate_bill([l.price_at_booking for l in links], rate, extra)

    method = request.form.get("payment_method", "") if request.method == "POST" else ""
    paid_raw = request.form.get("amount_paid", "") if request.method == "POST" else ""

    if request.method == "POST" and not blocked:
        total = bill["total"]
        paid = Decimal("0")

        # Rules 1 and 3: a usable, non-negative amount, and a chosen method.
        if not paid_raw.strip():
            errors.append("Please enter the amount paid.")
        else:
            paid = money(_read_amount(paid_raw, "Amount paid", errors, maximum=MAX_PAYMENT))
        if method not in METHOD_LABELS:
            errors.append("Please select a payment method.")

        # Rule 2: the amount paid must cover the amount due.
        if not errors and paid < total:
            errors.append(
                f"Amount paid ({_peso(paid)}) is not enough. "
                f"The amount due is {_peso(total)} (short by {_peso(total - paid)})."
            )

        if not errors:
            payment = Payment(
                appointment_id=appointment.appointment_id,
                subtotal=bill["subtotal"],
                discount=bill["discount"],
                total_amount=total,
                amount_paid=paid,
                change_due=money(paid - total),
                payment_method=method,
                payment_status="paid",
                payment_date=datetime.now(),
            )
            db.session.add(payment)
            try:
                db.session.commit()
            except (IntegrityError, DataError) as exc:
                db.session.rollback()
                detail = str(exc.orig).strip().splitlines()[0] if exc.orig else "value rejected"
                errors.append(f"The database rejected this payment: {detail}")
            else:
                flash(f"Payment recorded. Change due: {_peso(payment.change_due)}.", "success")
                # Lab 19: show the printable receipt right after a successful payment.
                return redirect(url_for("receipts.show_by_payment", payment_id=payment.payment_id))

    for e in errors:
        flash(e, "error")

    return render_template(
        "payments/new.html",
        appointment=appointment,
        links=links,
        bill=bill,
        blocked=blocked,
        rate_raw=rate_raw,
        extra_raw=extra_raw,
        methods=PAYMENT_METHODS,
        method=method,
        max_payment=MAX_PAYMENT,
        # Pre-fill the amount with exactly what is due, unless the cashier already typed one.
        paid_value=paid_raw if paid_raw else f"{bill['total']:.2f}",
    )