"""Lab 37 - Unit test: Staff registration (Labs 8-9, Course exam case, 35)."""
from models.models import Staff


def staff_form(ids, **changes):
    form = {"full_name": "Carlo Bautista", "position": "Service Provider",
            "specialization": "Barber", "course_id": str(ids["course"]),
            "contact_number": "0918 222 3333", "email": "carlo@example.com", "hire_date": "2026-06-01"}
    form.update(changes)
    return form


def test_register_valid_staff(client, ids):
    before = Staff.query.count()
    client.post("/staff/add", data=staff_form(ids))
    assert Staff.query.count() == before + 1
    saved = Staff.query.filter_by(full_name="Carlo Bautista").one()
    assert saved.course_id == ids["course"]
    assert saved.status == "available"


def test_staff_name_is_required(client, ids):
    before = Staff.query.count()
    client.post("/staff/add", data=staff_form(ids, full_name=""))
    assert Staff.query.count() == before


def test_course_is_required(client, ids):
    before = Staff.query.count()
    client.post("/staff/add", data=staff_form(ids, course_id=""))
    assert Staff.query.count() == before


def test_invalid_staff_contact_number_is_refused(client, ids):
    before = Staff.query.count()
    client.post("/staff/add", data=staff_form(ids, contact_number="12-34"))
    assert Staff.query.count() == before


def test_staff_status_can_be_changed(client, ids):
    client.post(f"/staff/{ids['ana']}/set-status", data={"status": "on_leave"})
    assert Staff.query.get(ids["ana"]).status == "on_leave"


def test_invalid_staff_status_is_refused(client, ids):
    client.post(f"/staff/{ids['ana']}/set-status", data={"status": "sleeping"})
    assert Staff.query.get(ids["ana"]).status == "available"
