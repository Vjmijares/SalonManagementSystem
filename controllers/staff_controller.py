"""
Laboratory Activity 8 - Develop Staff Registration
Laboratory Activity 9 - Develop Staff Management and Availability
Exam Case          - Course field on the Staff form (dynamic dropdown)
"""
import re
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.models import Staff, StaffSchedule
from models.course import Course

staff_bp = Blueprint("staff", __name__, url_prefix="/staff")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")

SPECIALIZATIONS = [
    "Hair Stylist",
    "Barber",
    "Nail Technician",
    "Makeup Artist",
    "Massage Therapist",
    "Facial Specialist",
    "Other",
]
POSITIONS = ["Service Provider", "Receptionist", "Manager", "Owner"]
STATUS_OPTIONS = ["available", "unavailable", "on_leave"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _form_options():
    """Everything the add/edit forms need, including the course list from the database."""
    return {
        "specializations": SPECIALIZATIONS,
        "positions": POSITIONS,
        "courses": Course.query.order_by(Course.course_code).all(),
    }


def _validate_staff_form(form):
    errors = []

    full_name = (form.get("full_name") or "").strip()
    position = (form.get("position") or "").strip()
    specialization = (form.get("specialization") or "").strip()
    contact_number = (form.get("contact_number") or "").strip()
    email = (form.get("email") or "").strip()
    hire_date_raw = (form.get("hire_date") or "").strip()
    course_raw = (form.get("course_id") or "").strip()

    if not full_name:
        errors.append("Staff name is required.")
    if not position:
        errors.append("Position is required.")
    if contact_number and not PHONE_RE.match(contact_number):
        errors.append("Contact number format looks invalid.")
    if email and not EMAIL_RE.match(email):
        errors.append("Email format looks invalid.")

    hire_date = None
    if hire_date_raw:
        try:
            hire_date = datetime.strptime(hire_date_raw, "%Y-%m-%d").date()
        except ValueError:
            errors.append("Hire date must be a valid date.")

    # --- Course (dynamic dropdown from the courses table) ---
    course_id = None
    if not course_raw:
        errors.append("Please select a course.")
    elif not course_raw.isdigit() or db.session.get(Course, int(course_raw)) is None:
        errors.append("The selected course does not exist.")
    else:
        course_id = int(course_raw)

    cleaned = {
        "full_name": full_name,
        "position": position or None,
        "specialization": specialization or None,
        "contact_number": contact_number or None,
        "email": email or None,
        "hire_date": hire_date,
        "course_id": course_id,
    }
    return errors, cleaned


@staff_bp.route("/")
def list_staff():
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status") or ""
    course_filter = request.args.get("course_id") or ""

    query = Staff.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Staff.full_name.ilike(like))
            | (Staff.contact_number.ilike(like))
            | (Staff.email.ilike(like))
            | (Staff.specialization.ilike(like))
        )
    if status in STATUS_OPTIONS:
        query = query.filter(Staff.status == status)
    if course_filter.isdigit():
        query = query.filter(Staff.course_id == int(course_filter))

    staff_list = query.order_by(Staff.full_name).all()
    return render_template(
        "staff/list.html",
        staff_list=staff_list,
        q=q,
        status=status,
        course_filter=course_filter,
        courses=Course.query.order_by(Course.course_code).all(),
    )


@staff_bp.route("/add", methods=["GET", "POST"])
def add_staff():
    if request.method == "POST":
        errors, data = _validate_staff_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("staff/add.html", form=request.form, **_form_options())

        db.session.add(Staff(**data))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save staff member - check for a duplicate email.", "error")
            return render_template("staff/add.html", form=request.form, **_form_options())

        flash("Staff member registered successfully.", "success")
        return redirect(url_for("staff.list_staff"))

    return render_template("staff/add.html", form=None, **_form_options())


@staff_bp.route("/<int:staff_id>/edit", methods=["GET", "POST"])
def edit_staff(staff_id):
    staff = Staff.query.get_or_404(staff_id)

    if request.method == "POST":
        errors, data = _validate_staff_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("staff/edit.html", staff=staff, form=request.form, **_form_options())

        for key, value in data.items():
            setattr(staff, key, value)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not update staff member - check for a duplicate email.", "error")
            return render_template("staff/edit.html", staff=staff, form=request.form, **_form_options())

        flash("Staff member updated successfully.", "success")
        return redirect(url_for("staff.list_staff"))

    return render_template("staff/edit.html", staff=staff, form=None, **_form_options())


@staff_bp.route("/<int:staff_id>/set-status", methods=["POST"])
def set_status(staff_id):
    staff = Staff.query.get_or_404(staff_id)
    new_status = request.form.get("status")

    if new_status not in STATUS_OPTIONS:
        flash("Invalid status.", "error")
        return redirect(url_for("staff.list_staff"))

    staff.status = new_status
    db.session.commit()
    flash(f"{staff.full_name} marked as {new_status.replace('_', ' ')}.", "success")
    return redirect(url_for("staff.list_staff"))


@staff_bp.route("/<int:staff_id>/profile")
def staff_profile(staff_id):
    staff = Staff.query.get_or_404(staff_id)
    schedule_by_day = {s.day_of_week: s for s in staff.schedules}
    schedule_rows = [(day, schedule_by_day.get(day)) for day in DAY_NAMES]
    return render_template(
        "staff/profile.html", staff=staff, day_names=DAY_NAMES, schedule_rows=schedule_rows
    )


@staff_bp.route("/<int:staff_id>/schedule", methods=["GET", "POST"])
def edit_schedule(staff_id):
    staff = Staff.query.get_or_404(staff_id)

    if request.method == "POST":
        for day in DAY_NAMES:
            is_working = request.form.get(f"working_{day}") == "on"
            start_raw = (request.form.get(f"start_{day}") or "").strip()
            end_raw = (request.form.get(f"end_{day}") or "").strip()

            start_time = None
            end_time = None
            if is_working:
                try:
                    if start_raw:
                        start_time = datetime.strptime(start_raw, "%H:%M").time()
                    if end_raw:
                        end_time = datetime.strptime(end_raw, "%H:%M").time()
                except ValueError:
                    flash(f"Invalid time format for {day}.", "error")
                    continue

            entry = StaffSchedule.query.filter_by(staff_id=staff_id, day_of_week=day).first()
            if entry is None:
                entry = StaffSchedule(staff_id=staff_id, day_of_week=day)
                db.session.add(entry)

            entry.is_working = is_working
            entry.start_time = start_time
            entry.end_time = end_time

        db.session.commit()
        flash("Working schedule updated.", "success")
        return redirect(url_for("staff.staff_profile", staff_id=staff_id))

    schedule_by_day = {s.day_of_week: s for s in staff.schedules}
    schedule_rows = [(day, schedule_by_day.get(day)) for day in DAY_NAMES]
    return render_template("staff/schedule.html", staff=staff, schedule_rows=schedule_rows)