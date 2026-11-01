"""Lab 38 - Integration test: Customer -> Appointment."""
from models.models import Appointment, Customer
from tests.conftest import next_workday


def test_newly_registered_customer_can_be_booked(client, ids):
    client.post("/customers/add", data={"first_name": "Grace", "last_name": "Villanueva",
                                        "contact_number": "0917 555 0101", "email": "grace@example.com"})
    grace = Customer.query.filter_by(last_name="Villanueva").one()

    client.post("/appointments/add", data={
        "customer_id": str(grace.customer_id), "staff_id": str(ids["ana"]),
        "appointment_date": next_workday().isoformat(), "appointment_time": "11:00",
        "service_ids": [str(ids["service"])]})

    appt = Appointment.query.one()
    assert appt.customer_id == grace.customer_id
    assert appt.customer.first_name == "Grace"           # the appointment points to the registered record


def test_deactivated_customer_cannot_be_booked(client, ids):
    client.post(f"/customers/{ids['customer']}/toggle-status")          # Active -> Inactive
    assert Customer.query.get(ids["customer"]).status == "inactive"
    client.post("/appointments/add", data={
        "customer_id": str(ids["customer"]), "staff_id": str(ids["ana"]),
        "appointment_date": next_workday().isoformat(), "appointment_time": "11:00",
        "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 0


def test_customer_with_upcoming_appointment_cannot_be_deactivated(client, ids):
    client.post("/appointments/add", data={
        "customer_id": str(ids["customer"]), "staff_id": str(ids["ana"]),
        "appointment_date": next_workday().isoformat(), "appointment_time": "11:00",
        "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 1
    client.post(f"/customers/{ids['customer']}/toggle-status")
    assert Customer.query.get(ids["customer"]).status == "active"       # still active


def test_unregistered_customer_cannot_be_booked(client, ids):
    client.post("/appointments/add", data={
        "customer_id": "99999", "staff_id": str(ids["ana"]),
        "appointment_date": next_workday().isoformat(), "appointment_time": "11:00",
        "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 0
