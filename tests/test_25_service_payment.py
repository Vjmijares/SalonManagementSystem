"""Lab 38 - Integration test: Service -> Payment (Lab 33)."""
from decimal import Decimal

from models.models import Appointment, Payment, Service
from tests.conftest import book


def _two_service_appointment(client, ids):
    client.post("/services/add", data={"name": "Blow Dry", "category_id": str(ids["category"]),
                                       "duration_minutes": "20", "price": "150"})
    blow = Service.query.filter_by(name="Blow Dry").one().service_id
    book(client, ids, services=[str(ids["service"]), str(blow)])
    a = Appointment.query.one().appointment_id
    client.post(f"/processing/{a}/confirm")
    return a, ids["service"], blow


def pay(client, a, amount):
    return client.post(f"/payments/new/{a}", data={"amount_paid": amount, "payment_method": "cash",
                                                   "discount_rate": "", "additional_charge": ""})


def test_bill_grows_as_services_are_completed(client, ids):
    a, haircut, blow = _two_service_appointment(client, ids)
    assert b"0.00" in client.get(f"/billing/{a}").data                    # nothing done yet

    client.post(f"/processing/{a}/start/{haircut}")
    client.post(f"/processing/{a}/complete/{haircut}")
    page = client.get(f"/billing/{a}").data
    assert b"1 completed service" in page and b"250.00" in page

    client.post(f"/processing/{a}/start/{blow}")
    client.post(f"/processing/{a}/complete/{blow}")
    assert b"400.00" in client.get(f"/billing/{a}").data                  # both services on the bill


def test_payment_blocked_until_all_services_done(client, ids):
    a, haircut, _ = _two_service_appointment(client, ids)
    client.post(f"/processing/{a}/start/{haircut}")
    client.post(f"/processing/{a}/complete/{haircut}")
    pay(client, a, "500")
    assert Payment.query.count() == 0


def test_payment_amount_equals_completed_services(client, ids):
    a, haircut, blow = _two_service_appointment(client, ids)
    for s in (haircut, blow):
        client.post(f"/processing/{a}/start/{s}")
        client.post(f"/processing/{a}/complete/{s}")
    pay(client, a, "500")
    p = Payment.query.one()
    assert p.total_amount == Decimal("400.00")
    assert p.change_due == Decimal("100.00")
