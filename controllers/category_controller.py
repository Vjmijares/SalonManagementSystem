"""
Service Category Management controller.

Laboratory Activity 3 - Develop Service Category Management
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.models import ServiceCategory

category_bp = Blueprint("categories", __name__, url_prefix="/categories")


@category_bp.route("/")
def list_categories():
    """View + search categories."""
    query = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "")

    categories_query = ServiceCategory.query
    if query:
        categories_query = categories_query.filter(ServiceCategory.name.ilike(f"%{query}%"))
    if status_filter in ("active", "inactive"):
        categories_query = categories_query.filter(ServiceCategory.status == status_filter)

    categories = categories_query.order_by(ServiceCategory.name).all()
    return render_template(
        "categories/list.html",
        categories=categories,
        query=query,
        status_filter=status_filter,
    )


@category_bp.route("/add", methods=["GET", "POST"])
def add_category():
    """Add category."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "error")
            return render_template("categories/form.html", category=None, form_data=request.form)

        new_category = ServiceCategory(name=name, description=description, status="active")
        db.session.add(new_category)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash(f'A category named "{name}" already exists.', "error")
            return render_template("categories/form.html", category=None, form_data=request.form)

        flash(f'Category "{name}" added successfully.', "success")
        return redirect(url_for("categories.list_categories"))

    return render_template("categories/form.html", category=None, form_data=None)


@category_bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
def edit_category(category_id):
    """Edit category."""
    category = ServiceCategory.query.get_or_404(category_id)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "error")
            return render_template("categories/form.html", category=category, form_data=request.form)

        category.name = name
        category.description = description
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash(f'A category named "{name}" already exists.', "error")
            return render_template("categories/form.html", category=category, form_data=request.form)

        flash(f'Category "{name}" updated successfully.', "success")
        return redirect(url_for("categories.list_categories"))

    return render_template("categories/form.html", category=category, form_data=None)


@category_bp.route("/<int:category_id>/toggle-status", methods=["POST"])
def toggle_status(category_id):
    """Delete/deactivate category (soft delete — toggles active/inactive)."""
    category = ServiceCategory.query.get_or_404(category_id)
    category.status = "inactive" if category.status == "active" else "active"
    db.session.commit()
    flash(f'Category "{category.name}" marked as {category.status}.', "success")
    return redirect(url_for("categories.list_categories"))
