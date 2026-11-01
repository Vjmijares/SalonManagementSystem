"""Lab 37 - Unit test: Service registration (Labs 4, 35)."""
from models.models import Service
from utils import validators as v


def service_form(ids, **changes):
    form = {"name": "Hair Spa", "category_id": str(ids["category"]), "description": "Treatment",
            "duration_minutes": "60", "price": "450.00"}
    form.update(changes)
    return form


def test_register_valid_service(client, ids):
    before = Service.query.count()
    client.post("/services/add", data=service_form(ids))
    assert Service.query.count() == before + 1
    saved = Service.query.filter_by(name="Hair Spa").one()
    assert float(saved.price) == 450.00
    assert saved.duration_minutes == 60


def test_service_name_is_required(client, ids):
    before = Service.query.count()
    client.post("/services/add", data=service_form(ids, name=""))
    assert Service.query.count() == before


def test_invalid_prices_are_refused(client, ids):
    before = Service.query.count()
    for bad in ["0", "-50", "abc", "250.555", "999999"]:
        client.post("/services/add", data=service_form(ids, name=f"Test {bad}", price=bad))
    assert Service.query.count() == before


def test_invalid_duration_is_refused(client, ids):
    before = Service.query.count()
    client.post("/services/add", data=service_form(ids, duration_minutes="0"))
    client.post("/services/add", data=service_form(ids, duration_minutes="ninety"))
    assert Service.query.count() == before


def test_duplicate_service_name_in_category_is_refused(client, ids):
    before = Service.query.count()
    client.post("/services/add", data=service_form(ids, name="haircut"))
    assert Service.query.count() == before


def test_price_validator():
    assert v.service_price("250") is None
    assert v.service_price("250.50") is None
    assert v.service_price("0") is not None
    assert v.service_price("") is not None
