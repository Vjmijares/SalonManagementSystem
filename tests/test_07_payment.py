"""Lab 37 - Unit test: Payment (Labs 17-19, 33, 35)."""
from decimal import Decimal

from models.models import Appointment, Payment, Receipt
from utils import validators as v
from tests.conftest import book, make_completed_appointment


def pay(client, appointment_id, amount="300", method="cash"):
    return client.post(f"/payments/new/{appointment_id}",
                       data={"amount_paid": amount, "payment_method": method,
                             "discount_rate": "", "additional_charge": ""})


def test_valid_payment_is_saved_with_change(client, ids):
    appointment_id = make_completed_appointment(ids)
    pay(client, appointment_id, "300")
    payment = Payment.query.one()
    assert payment.payment_status == "paid"
    assert payment.total_amount == Decimal("250.00")
    assert payment.change_due == Decimal("50.00")


def test_receipt_is_issued_after_payment(client, ids):
    appointment_id = make_completed_appointment(ids)
    r = pay(client, appointment_id, "250", "e_wallet")
    assert "/receipts/" in r.headers.get("Location", "")
    client.get(r.headers["Location"])
    assert Receipt.query.count() == 1


def test_insufficient_amount_is_refused(client, ids):
    appointment_id = make_completed_appointment(ids)
    pay(client, appointment_id, "200")
    assert Payment.query.filter_by(payment_status="paid").count() == 0


def test_negative_or_text_amount_is_refused(client, ids):
    appointment_id = make_completed_appointment(ids)
    pay(client, appointment_id, "-100")
    pay(client, appointment_id, "abc")
    assert Payment.query.count() == 0


def test_payment_method_is_required(client, ids):
    appointment_id = make_completed_appointment(ids)
    pay(client, appointment_id, "300", "")
    assert Payment.query.count() == 0


def test_cannot_pay_before_services_are_completed(client, ids):
    book(client, ids)
    pay(client, Appointment.query.one().appointment_id, "300")
    assert Payment.query.count() == 0


def test_duplicate_payment_is_refused(client, ids):
    appointment_id = make_completed_appointment(ids)
    pay(client, appointment_id, "300")
    pay(client, appointment_id, "300")
    assert Payment.query.count() == 1


def test_payment_validators():
    assert v.payment_amount("250") is None
    assert v.payment_amount("200", due=250) is not None
    assert v.payment_method("cash") is None
    assert v.payment_method("bitcoin") is not None
