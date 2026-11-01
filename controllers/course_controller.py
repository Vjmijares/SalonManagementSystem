"""
Exam Case - Course Management (CRUD)

  /courses/                    list + search (Read)
  /courses/add                 add a course (Create)
  /courses/<id>                view one course and the staff linked to it (Read)
  /courses/<id>/edit           edit a course (Update)
  /courses/<id>/delete  POST   delete a course (Delete) - blocked while staff use it

It also gives every template a course_options() function, so the Staff
form's Course dropdown is always filled from the courses table.
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError
from models.database import db
from models.course import Course
from models.models import Staff

course_bp = Blueprint("courses", __name__, url_prefix="/courses")


@course_bp.app_context_processor
def inject_course_options():
    """Dynamic dropdown source: course_options() in any template."""
    def course_options():
        return Course.query.order_by(Course.course_code).all()
    return {"course_options": course_options}


def _validate(form, course_id=None):
    errors = []
    code = (form.get("course_code") or "").strip().upper()
    name = (form.get("course_name") or "").strip()
    description = (form.get("description") or "").strip()

    if not code:
        errors.append("Course code is required.")
    elif len(code) > 20:
        errors.append("Course code must be 20 characters or less.")
    if not name:
        errors.append("Course name is required.")
    elif len(name) > 150:
        errors.append("Course name must be 150 characters or less.")

    if code:
        dup = Course.query.filter(db.func.upper(Course.course_code) == code)
        if course_id:
            dup = dup.filter(Course.course_id != course_id)
        if dup.first():
            errors.append(f"Course code {code} already exists.")

    return errors, {"course_code": code, "course_name": name, "description": description or None}


@course_bp.route("/")
def list_courses():
    q = (request.args.get("q") or "").strip()
    query = Course.query
    if q:
        like = f"%{q}%"
        query = query.filter(Course.course_code.ilike(like) | Course.course_name.ilike(like))
    courses = query.order_by(Course.course_code).all()

    counts = dict(
        db.session.query(Staff.course_id, db.func.count(Staff.staff_id))
        .filter(Staff.course_id.isnot(None))
        .group_by(Staff.course_id).all()
    )
    return render_template("courses/list.html", courses=courses, counts=counts, q=q)


@course_bp.route("/add", methods=["GET", "POST"])
def add_course():
    if request.method == "POST":
        errors, data = _validate(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("courses/form.html", course=None, form=request.form)
        db.session.add(Course(**data))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save the course - the code may already exist.", "error")
            return render_template("courses/form.html", course=None, form=request.form)
        flash(f"Course {data['course_code']} added.", "success")
        return redirect(url_for("courses.list_courses"))
    return render_template("courses/form.html", course=None, form=None)


@course_bp.route("/<int:course_id>")
def view_course(course_id):
    course = Course.query.get_or_404(course_id)
    staff = Staff.query.filter_by(course_id=course_id).order_by(Staff.full_name).all()
    return render_template("courses/view.html", course=course, staff=staff)


@course_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == "POST":
        errors, data = _validate(request.form, course_id)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("courses/form.html", course=course, form=request.form)
        for key, value in data.items():
            setattr(course, key, value)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Could not save the course - the code may already exist.", "error")
            return render_template("courses/form.html", course=course, form=request.form)
        flash(f"Course {course.course_code} updated.", "success")
        return redirect(url_for("courses.list_courses"))
    return render_template("courses/form.html", course=course, form=None)


@course_bp.route("/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    in_use = Staff.query.filter_by(course_id=course_id).count()
    if in_use:
        flash(f"Cannot delete {course.course_code}: {in_use} staff member(s) still use this course. "
              "Change their course first.", "error")
        return redirect(url_for("courses.list_courses"))
    db.session.delete(course)
    db.session.commit()
    flash(f"Course {course.course_code} deleted.", "success")
    return redirect(url_for("courses.list_courses"))
