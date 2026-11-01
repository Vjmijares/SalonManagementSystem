"""Lab 37 - Unit test: Customer registration (Labs 6, 35)."""
from models.models import Customer


def customer_form(**changes):
    form = {"first_name": "Juan", "last_name": "Dela Cruz", "contact_number": "0917 123 4567",
            "email": "juan@example.com", "address": "Baguio City"}
    form.update(changes)
    return form


def count():
    return Customer.query.count()


def test_register_valid_customer(client):
    before = count()
    client.post("/customers/add", data=customer_form())
    assert count() == before + 1
    saved = Customer.query.filter_by(last_name="Dela Cruz").one()
    assert saved.first_name == "Juan"
    assert saved.status == "active"


def test_first_name_is_required(client):
    before = count()
    client.post("/customers/add", data=customer_form(first_name="  "))
    assert count() == before


def test_last_name_is_required(client):
    before = count()
    client.post("/customers/add", data=customer_form(last_name=""))
    assert count() == before


def test_invalid_contact_number_is_refused(client):
    before = count()
    for bad in ["12345", "0917-ABC-4567", "0817 123 4567"]:
        client.post("/customers/add", data=customer_form(contact_number=bad))
    assert count() == before


def test_plus63_number_is_accepted(client):
    before = count()
    client.post("/customers/add", data=customer_form(contact_number="+63 917 555 0000"))
    assert count() == before + 1


def test_duplicate_contact_number_is_refused(client):
    before = count()
    client.post("/customers/add", data=customer_form(contact_number="0919-111-2222"))   # Michael's number
    assert count() == before


def test_duplicate_email_is_refused(client):
    before = count()
    client.post("/customers/add", data=customer_form(email="MICHAEL@example.com"))
    assert count() == before


def test_invalid_email_is_refused(client):
    before = count()
    client.post("/customers/add", data=customer_form(email="not-an-email"))
    assert count() == before


def test_editing_a_customer_keeps_their_own_number(client, ids):
    r = client.post(f"/customers/{ids['customer']}/edit", data=customer_form(
        first_name="Michael", last_name="Aquino", contact_number="09191112222",
        email="michael@example.com", address="New address"))
    assert r.status_code == 302                        # saved, not refused as a duplicate
