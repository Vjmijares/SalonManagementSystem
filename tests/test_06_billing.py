"""Lab 37 - Unit test: Billing (Labs 16, 33)."""
from decimal import Decimal

from controllers.billing_controller import billed_services
from models.database import db
from models.models import Appointment, ServiceTransaction
from utils.billing import calculate_bill
from tests.conftest import book, make_completed_appointment


def test_subtotal_is_sum_of_prices():
    assert calculate_bill([250, 800, 300])["subtotal"] == Decimal("1350.00")


def test_discount_and_additional_charge():
    bill = calculate_bill([250, 800, 300], discount_rate=10, additional=50)
    assert bill["discount"] == Decimal("135.00")
    assert bill["total"] == Decimal("1265.00")         # 1350 - 135 + 50


def test_rounding_to_the_centavo():
    bill = calculate_bill([Decimal("100.05")], discount_rate=10)
    assert bill["discount"] == Decimal("10.01")         # 10.005 rounds half-up
    assert bill["total"] == Decimal("90.04")


def test_no_float_errors():
    assert calculate_bill([Decimal("0.10"), Decimal("0.20")])["subtotal"] == Decimal("0.30")


def test_empty_bill_is_zero():
    assert calculate_bill([])["total"] == Decimal("0.00")


def test_only_completed_services_are_billed(client, ids):
    book(client, ids)
    appt = Appointment.query.one()
    completed, not_done = billed_services(appt)
    assert completed == [] and len(not_done) == 1      # nothing done yet -> nothing billed

    db.session.add(ServiceTransaction(appointment_id=appt.appointment_id, staff_id=ids["ana"],
                                      service_id=ids["service"], status="completed"))
    db.session.commit()
    completed, not_done = billed_services(appt)
    assert len(completed) == 1 and not_done == []


def test_bill_page_shows_total(client, ids):
    appointment_id = make_completed_appointment(ids)
    r = client.get(f"/billing/{appointment_id}?discount_rate=10")
    assert r.status_code == 200
    assert b"225.00" in r.data                          # 250 - 10%
