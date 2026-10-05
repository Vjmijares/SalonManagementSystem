"""
Customer Registration controller.

Laboratory Activity 6 - Develop Customer Registration
"""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.models import Customer

customer_bp = Blueprint("customers", __name__, url_prefix="/customers")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")


def _validate_customer_form(form):
    """Shared validation for add/edit. Returns (errors, cleaned_data)."""
    errors = []

    first_name = (form.get("first_name") or "").strip()
    last_name = (form.get("last_name") or "").strip()
    contact_number = (form.get("contact_number") or "").strip()
    email = (form.get("email") or "").strip()
    address = (form.get("address") or "").strip()

    if not first_name:
        errors.append("First name is required.")
    if not last_name:
        errors.append("Last name is required.")
    if not contact_number:
        errors.append("Contact number is required.")
    elif not PHONE_RE.match(contact_number):
        errors.append("Contact number format looks invalid.")
    if email and not EMAIL_RE.match(email):
        errors.append("Email format looks invalid.")

    cleaned = {
        "first_name": first_name,
        "last_name": last_name,
        "contact_number": contact_number,
        "email": email or None,
        "address": address or None,
    }
    return errors, cleaned


@customer_bp.route("/")
def list_customers():
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status") or ""

    query = Customer.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Customer.first_name.ilike(like))
            | (Customer.last_name.ilike(like))
            | (Customer.contact_number.ilike(like))
            | (Customer.email.ilike(like))
        )
    if status in ("active", "inactive"):
        query = query.filter(Customer.status == status)

    customers = query.order_by(Customer.last_name, Customer.first_name).all()
    return render_template(
        "customers/list.html", customers=customers, q=q, status=status
    )


@customer_bp.route("/add", methods=["GET", "POST"])
def add_customer():
    if request.method == "POST":
        errors, data = _validate_customer_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("customers/add.html", form=request.form)

        customer = Customer(**data)
        db.session.add(customer)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save customer — check for duplicate details.", "error")
            return render_template("customers/add.html", form=request.form)

        flash("Customer registered successfully.", "success")
        return redirect(url_for("customers.list_customers"))

    return render_template("customers/add.html", form={})


@customer_bp.route("/<int:customer_id>/edit", methods=["GET", "POST"])
def edit_customer(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    if request.method == "POST":
        errors, data = _validate_customer_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("customers/edit.html", customer=customer, form=request.form)

        customer.first_name = data["first_name"]
        customer.last_name = data["last_name"]
        customer.contact_number = data["contact_number"]
        customer.email = data["email"]
        customer.address = data["address"]

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not update customer — check for duplicate details.", "error")
            return render_template("customers/edit.html", customer=customer, form=request.form)

        flash("Customer updated successfully.", "success")
        return redirect(url_for("customers.list_customers"))

    return render_template("customers/edit.html", customer=customer, form=None)


@customer_bp.route("/<int:customer_id>/toggle-status", methods=["POST"])
def toggle_status(customer_id):
    customer = Customer.query.get_or_404(customer_id)
    customer.status = "inactive" if customer.status == "active" else "active"
    db.session.commit()
    flash(f"Customer {'deactivated' if customer.status == 'inactive' else 'reactivated'}.", "success")
    return redirect(url_for("customers.list_customers"))
