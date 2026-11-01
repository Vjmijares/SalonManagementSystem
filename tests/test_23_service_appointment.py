"""Lab 38 - Integration test: Service -> Appointment."""
from decimal import Decimal

from models.database import db
from models.models import AppointmentService, Service
from tests.conftest import book


def test_new_service_can_be_booked(client, ids):
    client.post("/services/add", data={"name": "Hair Spa", "category_id": str(ids["category"]),
                                       "duration_minutes": "60", "price": "450"})
    spa = Service.query.filter_by(name="Hair Spa").one()
    book(client, ids, services=[str(spa.service_id)])
    link = AppointmentService.query.one()
    assert link.service_id == spa.service_id
    assert link.price_at_booking == Decimal("450.00")


def test_price_is_locked_when_booked(client, ids):
    book(client, ids)
    Service.query.get(ids["service"]).price = Decimal("300.00")     # price goes up later
    db.session.commit()
    assert AppointmentService.query.one().price_at_booking == Decimal("250.00")


def test_several_services_on_one_appointment(client, ids):
    client.post("/services/add", data={"name": "Blow Dry", "category_id": str(ids["category"]),
                                       "duration_minutes": "20", "price": "150"})
    blow = Service.query.filter_by(name="Blow Dry").one()
    book(client, ids, services=[str(ids["service"]), str(blow.service_id)])
    assert AppointmentService.query.count() == 2
    assert sum(l.price_at_booking for l in AppointmentService.query.all()) == Decimal("400.00")


def test_service_length_blocks_overlapping_booking(client, ids):
    # Haircut 30 min at 10:00 -> 10:15 overlaps for the same staff member
    book(client, ids, at="10:00")
    from models.models import Customer, Appointment
    db.session.add(Customer(first_name="Elena", last_name="Torres", contact_number="09175550202", status="active"))
    db.session.commit()
    elena = Customer.query.filter_by(last_name="Torres").one()
    client.post("/appointments/add", data={
        "customer_id": str(elena.customer_id), "staff_id": str(ids["ana"]),
        "appointment_date": Appointment.query.one().appointment_date.isoformat(),
        "appointment_time": "10:15", "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 1
