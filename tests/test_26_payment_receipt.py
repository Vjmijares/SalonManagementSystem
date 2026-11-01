"""Lab 38 - Integration test: Payment -> Receipt -> History -> Reports."""
from models.history import CustomerServiceHistory
from models.models import Appointment, Payment, Receipt
from tests.conftest import book


def _paid_appointment(client, ids):
    book(client, ids)
    a = Appointment.query.one()
    client.post(f"/processing/{a.appointment_id}/confirm")
    client.post(f"/processing/{a.appointment_id}/start/{ids['service']}")
    client.post(f"/processing/{a.appointment_id}/complete/{ids['service']}")
    r = client.post(f"/payments/new/{a.appointment_id}", data={
        "amount_paid": "300", "payment_method": "cash", "discount_rate": "", "additional_charge": ""})
    return a, r


def test_payment_goes_straight_to_the_receipt(client, ids):
    _, r = _paid_appointment(client, ids)
    assert "/receipts/" in r.headers.get("Location", "")
    client.get(r.headers["Location"])
    receipt = Receipt.query.one()
    assert receipt.payment_id == Payment.query.one().payment_id
    assert receipt.receipt_number


def test_opening_the_receipt_twice_keeps_one_number(client, ids):
    _, r = _paid_appointment(client, ids)
    client.get(r.headers["Location"])
    client.get(r.headers["Location"])
    assert Receipt.query.count() == 1


def test_payment_is_recorded_in_customer_history(client, ids):
    a, _ = _paid_appointment(client, ids)
    history = CustomerServiceHistory.query.filter_by(appointment_id=a.appointment_id).one()
    assert history.customer_id == ids["customer"]
    assert "Haircut" in history.services
    assert float(history.amount) == 250.00


def test_payment_shows_in_reports_and_dashboard(client, ids):
    a, _ = _paid_appointment(client, ids)
    day = a.appointment_date.isoformat()
    assert b"Haircut" in client.get("/reports/sales").data
    assert b"250.00" in client.get(f"/reports/revenue?start={day}&end={day}&date_from={day}&date_to={day}").data
    assert client.get("/").status_code == 200


def test_journey_shows_every_step_done(client, ids):
    a, r = _paid_appointment(client, ids)
    client.get(r.headers["Location"])                       # issue the receipt
    page = client.get(f"/workflow/journey/{a.appointment_id}").data
    assert b"Every step is complete" in page
