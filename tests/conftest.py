"""
Laboratory Activity 37 - Unit Testing (shared test setup)

Every test gets a brand-new, EMPTY in-memory SQLite database, built from the
same models as the real system. Your PostgreSQL database is never touched:
the URI is replaced before the app is created, and a safety check stops the
tests if the app is not on the test database.

Sample data created for each test:
    roles        Administrator, Manager, Receptionist, Staff, Cashier
    users        admin / Admin1234 (Administrator), cashier1 / Cashier123 (Cashier)
    category     Hair Services
    service      Haircut - 30 min - P250.00
    course       HD-NCII
    staff        Ana Reyes - available - works Monday to Saturday 09:00-18:00
                 Rosa Garcia - on leave
    customer     Michael Aquino - 09191112222 - michael@example.com
"""
import os
import sys
from datetime import date, datetime, time, timedelta

import pytest

# Make "import app", "import config", "from models ..." work from the tests folder
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
os.chdir(PROJECT_ROOT)

os.environ["DATABASE_URL"] = "sqlite://"
import config  # noqa: E402

config.Config.SQLALCHEMY_DATABASE_URI = "sqlite://"
config.Config.SQLALCHEMY_ENGINE_OPTIONS = {}
config.Config.TESTING = True
config.Config.SECRET_KEY = "unit-tests"

from app import create_app  # noqa: E402
from models.database import db  # noqa: E402
from models.models import (  # noqa: E402
    Appointment, AppointmentService, Customer, Service, ServiceCategory,
    ServiceTransaction, Staff, StaffSchedule, User, UserRole,
)
from models.course import Course  # noqa: E402
from werkzeug.security import generate_password_hash  # noqa: E402

ADMIN_PASSWORD = "Admin1234"
CASHIER_PASSWORD = "Cashier123"
WORK_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def next_workday(days_ahead=1):
    """A future date that is not a Sunday (Ana works Monday to Saturday)."""
    day = date.today() + timedelta(days=days_ahead)
    while day.weekday() == 6:
        day += timedelta(days=1)
    return day


@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="unit-tests")
    with app.app_context():
        assert db.engine.url.drivername.startswith("sqlite"), \
            "STOP: tests must never run on the real database"
        db.create_all()
        _seed()
        yield app
        db.session.remove()
        db.drop_all()

    # forget failed login attempts between tests
    import controllers.auth_controller as auth
    auth._failed_logins.clear()


def _seed():
    roles = {}
    for name in ["Administrator", "Manager", "Receptionist", "Staff", "Cashier"]:
        roles[name] = UserRole(role_name=name)
        db.session.add(roles[name])
    db.session.flush()
    db.session.add_all([
        User(username="admin", password_hash=generate_password_hash(ADMIN_PASSWORD),
             role_id=roles["Administrator"].role_id, status="active"),
        User(username="cashier1", password_hash=generate_password_hash(CASHIER_PASSWORD),
             role_id=roles["Cashier"].role_id, status="active"),
    ])
    hair = ServiceCategory(name="Hair Services")
    db.session.add(hair)
    db.session.flush()
    db.session.add(Service(category_id=hair.category_id, name="Haircut",
                           duration_minutes=30, price=250, status="active"))
    db.session.add(Course(course_code="HD-NCII", course_name="Hairdressing NC II"))
    ana = Staff(full_name="Ana Reyes", position="Service Provider",
                specialization="Hair Stylist", status="available")
    rosa = Staff(full_name="Rosa Garcia", position="Service Provider", status="on_leave")
    db.session.add_all([ana, rosa])
    db.session.flush()
    for day in WORK_DAYS:
        db.session.add(StaffSchedule(staff_id=ana.staff_id, day_of_week=day, is_working=True,
                                     start_time=time(9, 0), end_time=time(18, 0)))
    db.session.add(Customer(first_name="Michael", last_name="Aquino", contact_number="09191112222",
                            email="michael@example.com", status="active"))
    db.session.commit()


@pytest.fixture
def client(app):
    """Logged in as the administrator."""
    c = app.test_client()
    r = c.post("/login", data={"username": "admin", "password": ADMIN_PASSWORD})
    assert r.status_code == 302, "admin login failed in test setup"
    return c


@pytest.fixture
def ids(app):
    """IDs of the sample records."""
    return {
        "customer": Customer.query.filter_by(last_name="Aquino").one().customer_id,
        "service": Service.query.filter_by(name="Haircut").one().service_id,
        "category": ServiceCategory.query.one().category_id,
        "ana": Staff.query.filter_by(full_name="Ana Reyes").one().staff_id,
        "rosa": Staff.query.filter_by(full_name="Rosa Garcia").one().staff_id,
        "course": Course.query.one().course_id,
    }


def book(client, ids, day=None, at="10:00", staff="ana", services=None):
    """Book an appointment through the real booking form."""
    return client.post("/appointments/add", data={
        "customer_id": str(ids["customer"]),
        "staff_id": str(ids[staff]),
        "appointment_date": (day or next_workday()).isoformat(),
        "appointment_time": at,
        "service_ids": services if services is not None else [str(ids["service"])],
    })


def make_completed_appointment(ids, price=250):
    """An appointment whose service is already completed (ready for billing)."""
    appt = Appointment(customer_id=ids["customer"], staff_id=ids["ana"],
                       appointment_date=next_workday(), appointment_time=time(10, 0), status="completed")
    db.session.add(appt)
    db.session.flush()
    db.session.add(AppointmentService(appointment_id=appt.appointment_id,
                                      service_id=ids["service"], price_at_booking=price))
    db.session.add(ServiceTransaction(appointment_id=appt.appointment_id, staff_id=ids["ana"],
                                      service_id=ids["service"], status="completed",
                                      started_at=datetime.now(), completed_at=datetime.now()))
    db.session.commit()
    return appt.appointment_id
