"""Lab 38 - Integration test: Staff -> Appointment (registration, schedule, availability)."""
from models.models import Appointment, Staff
from tests.conftest import book, next_workday

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def test_new_staff_with_schedule_can_be_booked(client, ids):
    client.post("/staff/add", data={"full_name": "Carlo Bautista", "position": "Service Provider",
                                    "course_id": str(ids["course"]), "contact_number": "0918 222 3333"})
    carlo = Staff.query.filter_by(full_name="Carlo Bautista").one()
    day = next_workday()

    # no schedule yet -> not bookable
    client.post("/appointments/add", data={
        "customer_id": str(ids["customer"]), "staff_id": str(carlo.staff_id),
        "appointment_date": day.isoformat(), "appointment_time": "10:00", "service_ids": [str(ids["service"])]})
    assert Appointment.query.count() == 0

    # set his working day through the schedule page, then book again
    form = {}
    for d in DAYS:
        if d == DAYS[day.weekday()]:
            form.update({f"working_{d}": "on", f"start_{d}": "09:00", f"end_{d}": "17:00"})
    client.post(f"/staff/{carlo.staff_id}/schedule", data=form)
    client.post("/appointments/add", data={
        "customer_id": str(ids["customer"]), "staff_id": str(carlo.staff_id),
        "appointment_date": day.isoformat(), "appointment_time": "10:00", "service_ids": [str(ids["service"])]})
    assert Appointment.query.one().staff_id == carlo.staff_id


def test_staff_put_on_leave_is_no_longer_bookable(client, ids):
    client.post(f"/staff/{ids['ana']}/set-status", data={"status": "on_leave"})
    book(client, ids)
    assert Appointment.query.count() == 0


def test_availability_api_shows_booked_staff(client, ids):
    day = next_workday()
    book(client, ids, day=day, at="10:00")
    data = client.get(f"/integration/staff-availability?date={day.isoformat()}&time=10:00&minutes=30").get_json()
    ana = next(s for s in data["staff"] if s["staff_id"] == ids["ana"])
    rosa = next(s for s in data["staff"] if s["staff_id"] == ids["rosa"])
    assert ana["available"] is False and "Booked" in ana["reason"]
    assert rosa["available"] is False and rosa["reason"] == "On leave"


def test_same_staff_free_again_after_cancellation(client, ids):
    day = next_workday()
    book(client, ids, day=day, at="10:00")
    appt = Appointment.query.one()
    client.post(f"/appointments/{appt.appointment_id}/set-status", data={"status": "cancelled"})
    data = client.get(f"/integration/staff-availability?date={day.isoformat()}&time=10:00&minutes=30").get_json()
    assert next(s for s in data["staff"] if s["staff_id"] == ids["ana"])["available"] is True
