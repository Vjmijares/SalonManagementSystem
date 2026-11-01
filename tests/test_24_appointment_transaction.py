"""Lab 38 - Integration test: Appointment -> Service Transaction (Lab 32 workflow)."""
from models.models import Appointment, ServiceTransaction
from tests.conftest import book


def _appointment(client, ids):
    book(client, ids)
    return Appointment.query.one().appointment_id


def status(appointment_id):
    return Appointment.query.get(appointment_id).status


def test_full_status_flow(client, ids):
    a, s = _appointment(client, ids), ids["service"]
    assert status(a) == "pending"
    client.post(f"/processing/{a}/confirm")
    assert status(a) == "confirmed"
    client.post(f"/processing/{a}/start/{s}")
    assert status(a) == "in_service"
    t = ServiceTransaction.query.one()
    assert t.status == "in_progress" and t.staff_id == ids["ana"] and t.started_at is not None
    client.post(f"/processing/{a}/complete/{s}")
    assert status(a) == "completed"
    assert ServiceTransaction.query.one().completed_at is not None


def test_cannot_start_before_confirming(client, ids):
    a = _appointment(client, ids)
    client.post(f"/processing/{a}/start/{ids['service']}")
    assert ServiceTransaction.query.count() == 0


def test_service_started_only_once(client, ids):
    a = _appointment(client, ids)
    client.post(f"/processing/{a}/confirm")
    client.post(f"/processing/{a}/start/{ids['service']}")
    client.post(f"/processing/{a}/start/{ids['service']}")
    assert ServiceTransaction.query.count() == 1


def test_manual_completed_blocked_while_in_service(client, ids):
    a = _appointment(client, ids)
    client.post(f"/processing/{a}/confirm")
    client.post(f"/processing/{a}/start/{ids['service']}")
    client.post(f"/appointments/{a}/set-status", data={"status": "completed"})
    assert status(a) == "in_service"


def test_manual_completed_blocked_without_services(client, ids):
    a = _appointment(client, ids)
    client.post(f"/appointments/{a}/set-status", data={"status": "completed"})
    assert status(a) == "pending"
