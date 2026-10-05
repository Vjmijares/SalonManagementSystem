"""
Salon Service Registration controller.

Laboratory Activity 4 - Develop Salon Service Registration
"""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.models import Service, ServiceCategory

service_bp = Blueprint("services", __name__, url_prefix="/services")


def _validate_service_form(form):
    """Shared validation for add/edit. Returns (errors, cleaned_data)."""
    errors = []
    name = form.get("name", "").strip()
    category_id = form.get("category_id", "").strip()
    description = form.get("description", "").strip()
    duration_raw = form.get("duration_minutes", "").strip()
    price_raw = form.get("price", "").strip()

    if not name:
        errors.append("Service name is required.")
    if not category_id:
        errors.append("Category is required.")

    duration_minutes = None
    if not duration_raw:
        errors.append("Duration is required.")
    else:
        try:
            duration_minutes = int(duration_raw)
            if duration_minutes <= 0:
                errors.append("Duration must be a positive number of minutes.")
        except ValueError:
            errors.append("Duration must be a whole number.")

    price = None
    if not price_raw:
        errors.append("Price is required.")
    else:
        try:
            price = Decimal(price_raw)
            if price < 0:
                errors.append("Price cannot be negative.")
        except InvalidOperation:
            errors.append("Price must be a valid number.")

    return errors, {
        "name": name,
        "category_id": category_id,
        "description": description,
        "duration_minutes": duration_minutes,
        "price": price,
    }


@service_bp.route("/")
def list_services():
    """Display + search services."""
    query = request.args.get("q", "").strip()
    category_filter = request.args.get("category_id", "")
    status_filter = request.args.get("status", "")
    price_min_raw = request.args.get("price_min", "").strip()
    price_max_raw = request.args.get("price_max", "").strip()

    services_query = Service.query
    if query:
        services_query = services_query.filter(Service.name.ilike(f"%{query}%"))
    if category_filter.isdigit():
        services_query = services_query.filter(Service.category_id == int(category_filter))
    if status_filter in ("active", "inactive"):
        services_query = services_query.filter(Service.status == status_filter)

    # Apply price filters
    if price_min_raw:
        try:
            price_min = Decimal(price_min_raw)
            services_query = services_query.filter(Service.price >= price_min)
        except (ValueError, InvalidOperation):
            pass

    if price_max_raw:
        try:
            price_max = Decimal(price_max_raw)
            services_query = services_query.filter(Service.price <= price_max)
        except (ValueError, InvalidOperation):
            pass

    services = services_query.order_by(Service.name).all()
    categories = ServiceCategory.query.order_by(ServiceCategory.name).all()
    return render_template(
        "services/list.html",
        services=services,
        categories=categories,
        query=query,
        category_filter=category_filter,
        status_filter=status_filter,
        price_min=price_min_raw,
        price_max=price_max_raw,
    )


@service_bp.route("/<int:service_id>")
def view_service(service_id):
    """Display full details for a single service."""
    service = Service.query.get_or_404(service_id)
    return render_template("services/detail.html", service=service)

@service_bp.route("/add", methods=["GET", "POST"])
def add_service():
    """Register a new salon service."""
    categories = ServiceCategory.query.filter_by(status="active").order_by(ServiceCategory.name).all()

    if request.method == "POST":
        errors, data = _validate_service_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "services/form.html", service=None, categories=categories, form_data=request.form
            )

        new_service = Service(
            name=data["name"],
            category_id=int(data["category_id"]),
            description=data["description"],
            duration_minutes=data["duration_minutes"],
            price=data["price"],
            status="active",
        )
        db.session.add(new_service)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save the service. Check that the category is valid.", "error")
            return render_template(
                "services/form.html", service=None, categories=categories, form_data=request.form
            )

        flash(f'Service "{data["name"]}" added successfully.', "success")
        return redirect(url_for("services.list_services"))

    return render_template("services/form.html", service=None, categories=categories, form_data=None)


@service_bp.route("/<int:service_id>/edit", methods=["GET", "POST"])
def edit_service(service_id):
    """Edit an existing service."""
    service = Service.query.get_or_404(service_id)
    categories = ServiceCategory.query.filter_by(status="active").order_by(ServiceCategory.name).all()
    # Make sure the service's current category still shows up even if it was deactivated.
    if service.category not in categories:
        categories = [service.category] + categories

    if request.method == "POST":
        errors, data = _validate_service_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "services/form.html", service=service, categories=categories, form_data=request.form
            )

        service.name = data["name"]
        service.category_id = int(data["category_id"])
        service.description = data["description"]
        service.duration_minutes = data["duration_minutes"]
        service.price = data["price"]

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save changes. Check that the category is valid.", "error")
            return render_template(
                "services/form.html", service=service, categories=categories, form_data=request.form
            )

        flash(f'Service "{data["name"]}" updated successfully.', "success")
        return redirect(url_for("services.list_services"))

    return render_template("services/form.html", service=service, categories=categories, form_data=None)


@service_bp.route("/<int:service_id>/toggle-status", methods=["POST"])
def toggle_status(service_id):
    """Deactivate an unavailable service (or reactivate it)."""
    service = Service.query.get_or_404(service_id)
    service.status = "inactive" if service.status == "active" else "active"
    db.session.commit()
    flash(f'Service "{service.name}" marked as {service.status}.', "success")
    return redirect(url_for("services.list_services"))
