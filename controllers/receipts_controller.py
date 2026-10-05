"""
Receipt controller.

Laboratory Activity 19 - Generate Official Receipt

Shows a printable official receipt for a paid payment. The receipt is stored
in the receipts table (one per payment) the first time it is opened, which
also covers payments recorded before this lab existed.

The receipt number is built from the year and the payment's own ID, for
example OR-2026-000005. A payment ID is never reused, so a receipt number is
always unique.

This is a NEW file with its own blueprint, so no existing controller needs
to be overwritten.
"""
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.models import Payment, Receipt
from utils.billing import money
from controllers.payments_controller import METHOD_LABELS

receipts_bp = Blueprint("receipts", __name__, url_prefix="/receipts")


@receipts_bp.route("/payment/<int:payment_id>")
def show_by_payment(payment_id):
    payment = Payment.query.get(payment_id)
    if payment is None:
        flash("That payment doesn't exist.", "error")
        return redirect(url_for("payments.index"))

    # A receipt is only for a successful (fully paid) payment.
    if payment.payment_status != "paid":
        flash("A receipt is only issued for a payment that has been paid in full.", "error")
        return redirect(url_for("payments.index"))

    # Issue the receipt the first time it is opened; after that, reuse it.
    receipt = Receipt.query.filter_by(payment_id=payment.payment_id).first()
    if receipt is None:
        now = datetime.now()
        receipt = Receipt(
            payment_id=payment.payment_id,
            receipt_number=f"OR-{now:%Y}-{payment.payment_id:06d}",
            issued_at=now,
        )
        db.session.add(receipt)
        try:
            db.session.commit()
        except IntegrityError:
            # Two requests issued it at the same moment - use the one that won.
            db.session.rollback()
            receipt = Receipt.query.filter_by(payment_id=payment.payment_id).first()
            if receipt is None:
                flash("The receipt could not be issued. Please try again.", "error")
                return redirect(url_for("payments.index"))

    appointment = payment.appointment
    # Additional charges aren't stored on their own, but they can be worked
    # out exactly: total = subtotal - discount + additional charges.
    additional = money(payment.total_amount - (payment.subtotal - payment.discount))

    return render_template(
        "receipts/receipt.html",
        receipt=receipt,
        payment=payment,
        appointment=appointment,
        services=appointment.appointment_services,
        additional=additional,
        method_label=METHOD_LABELS.get(
            payment.payment_method, payment.payment_method.replace("_", " ").title()
        ),
    )
