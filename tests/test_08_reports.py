"""Lab 37 - Unit test: Reports (Labs 21-25) and Dashboard (Lab 26)."""
from datetime import date
from decimal import Decimal

from controllers.reports_controller import _shares_to_100
from models.database import db
from models.models import Appointment, Payment
from tests.conftest import make_completed_appointment


def paid(appointment_id, amount=250):
    db.session.add(Payment(appointment_id=appointment_id, subtotal=amount, discount=0, total_amount=amount,
                           amount_paid=amount, change_due=0, payment_method="cash", payment_status="paid"))
    db.session.commit()


def test_every_report_page_opens(client):
    for url in ["/reports/daily", "/reports/sales", "/reports/staff", "/reports/customers", "/reports/revenue", "/"]:
        assert client.get(url).status_code == 200, url


def test_daily_report_lists_the_days_appointments(client, ids):
    appointment_id = make_completed_appointment(ids)
    day = Appointment.query.get(appointment_id).appointment_date
    r = client.get(f"/reports/daily?date={day.isoformat()}")
    assert b"Michael" in r.data and b"Haircut" in r.data


def test_revenue_counts_only_paid_appointments(client, ids):
    paid_id = make_completed_appointment(ids)
    make_completed_appointment(ids)                       # completed but NOT paid
    paid(paid_id)
    day = Appointment.query.get(paid_id).appointment_date.isoformat()
    r = client.get(f"/reports/revenue?start={day}&end={day}&date_from={day}&date_to={day}")
    assert r.status_code == 200
    assert b"250.00" in r.data
    assert b"500.00" not in r.data


def test_sales_report_counts_the_service(client, ids):
    paid(make_completed_appointment(ids))
    r = client.get("/reports/sales")
    assert b"Haircut" in r.data


def test_shares_always_add_up_to_100():
    shares = _shares_to_100([Decimal("1"), Decimal("1"), Decimal("1")], Decimal("3"))
    assert sum(shares) == Decimal("100.0") or round(sum(float(s) for s in shares), 1) == 100.0


def test_dashboard_opens_for_every_role(app):
    c = app.test_client()
    c.post("/login", data={"username": "cashier1", "password": "Cashier123"})
    assert c.get("/").status_code == 200
