"""Lab 37 - Unit test: Login (Lab 27) and access control (Lab 28)."""
from controllers.auth_controller import password_problems
from models.database import db
from models.models import User
from tests.conftest import ADMIN_PASSWORD


def test_login_with_correct_password(app):
    c = app.test_client()
    r = c.post("/login", data={"username": "admin", "password": ADMIN_PASSWORD})
    assert r.status_code == 302                       # redirected to the dashboard
    with c.session_transaction() as s:
        assert s.get("user_id") is not None


def test_username_is_not_case_sensitive(app):
    r = app.test_client().post("/login", data={"username": "ADMIN", "password": ADMIN_PASSWORD})
    assert r.status_code == 302


def test_login_with_wrong_password_is_refused(app):
    c = app.test_client()
    r = c.post("/login", data={"username": "admin", "password": "wrong-pass1"})
    assert r.status_code == 200
    assert b"Invalid username or password" in r.data
    with c.session_transaction() as s:
        assert s.get("user_id") is None


def test_login_with_empty_fields_is_refused(app):
    r = app.test_client().post("/login", data={"username": "", "password": ""})
    assert b"Please enter your username and password" in r.data


def test_inactive_account_cannot_log_in(app):
    User.query.filter_by(username="admin").one().status = "inactive"
    db.session.commit()
    r = app.test_client().post("/login", data={"username": "admin", "password": ADMIN_PASSWORD})
    assert r.status_code == 200
    assert b"inactive" in r.data


def test_five_wrong_passwords_lock_the_username(app):
    c = app.test_client()
    for _ in range(5):
        c.post("/login", data={"username": "admin", "password": "wrong-pass1"})
    r = c.post("/login", data={"username": "admin", "password": ADMIN_PASSWORD})
    assert b"Too many failed attempts" in r.data


def test_pages_need_login(app):
    r = app.test_client().get("/customers/")
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


def test_logout_ends_the_session(client):
    client.get("/logout")
    assert client.get("/customers/").status_code == 302


def test_cashier_cannot_open_customers(app):
    c = app.test_client()
    c.post("/login", data={"username": "cashier1", "password": "Cashier123"})
    assert c.get("/customers/").status_code == 403
    assert c.get("/billing/").status_code == 200


def test_password_rules():
    assert password_problems("Salon2026") == []
    assert password_problems("short1")                 # too short
    assert password_problems("onlyletters")            # no number
    assert password_problems("12345678")               # no letter
    assert password_problems("admin123", "admin123")   # same as username
