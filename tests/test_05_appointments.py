"""Lab 37 - Unit test: Appointment creation (Labs 10-11, 29-31, 35)."""
from datetime import date, timedelta

from models.database import db
from models.models import Appointment, AppointmentService, Customer
from tests.conftest import book, next_workday


def test_book_valid_appointment(client, ids):
    book(client, ids)
    appt = Appointment.query.one()
    assert appt.status == "pending"
    assert appt.customer_id == ids["customer"]
    link = AppointmentService.query.one()
    assert float(link.price_at_booking) == 250.00      # price locked in at booking


def test_past_date_is_refused(client, ids):
    book(client, ids, day=date.today() - timedelta(days=1))
    assert Appointment.query.count() == 0


def test_too_far_ahead_is_refused(client, ids):
    book(client, ids, day=date.today() + timedelta(days=400))
    assert Appointment.query.count() == 0


def test_at_least_one_service_is_required(client, ids):
    book(client, ids, services=[])
    assert Appointment.query.count() == 0


def test_staff_on_leave_cannot_be_booked(client, ids):
    book(client, ids, staff="rosa")
    assert Appointment.query.count() == 0


def test_outside_working_hours_is_refused(client, ids):
    book(client, ids, at="20:00")                       # Ana works until 18:00
    assert Appointment.query.count() == 0


def test_staff_double_booking_is_refused(client, ids):
    day = next_workday()
    book(client, ids, day=day, at="10:00")
    db.session.add(Customer(first_name="Grace", last_name="Villanueva", contact_number="09175550000", status="active"))
    db.session.commit()
    other = Customer.query.filter_by(last_name="Villanueva").one().customer_id
    client.post("/appointments/add", data={
        "customer_id": str(other), "staff_id": str(ids["ana"]), "appointment_date": day.isoformat(),
        "appointment_time": "10:15", "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 1


def test_customer_double_booking_is_refused(client, ids):
    day = next_workday()
    book(client, ids, day=day, at="10:00")
    book(client, ids, day=day, at="10:00")              # same customer, same time again
    assert Appointment.query.count() == 1


def test_inactive_customer_cannot_be_booked(client, ids):
    Customer.query.get(ids["customer"]).status = "inactive"
    db.session.commit()
    book(client, ids)
    assert Appointment.query.count() == 0
