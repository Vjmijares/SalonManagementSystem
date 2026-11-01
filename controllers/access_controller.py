"""
Laboratory Activity 28 - Implement Role-Based Access Control

Every page belongs to a module (its blueprint). Each role may open only
the modules listed for it below - anything else shows "Access denied".

    Administrator  Full system (plus user management)
    Manager        Reports, staff, services (categories, services, staff, courses, reports)
    Receptionist   Customers, appointments (customers, history, appointments, calendar)
    Staff          Assigned appointments/services ("My Appointments" + processing
                   of their OWN appointments only)
    Cashier        Billing and payments (billing, payments, receipts)

The nav bar only shows the links the logged-in role can use.

Also adds:
  /my/appointments          Staff: the appointments assigned to them
  /users                    Administrator: user accounts (role, status, staff link)

This is a NEW file with its own blueprint. Register it AFTER auth_bp in app.py.
"""
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, flash, g, abort
from werkzeug.security import generate_password_hash

from models.database import db
from models.models import User, UserRole, Staff, Appointment, ServiceTransaction
from controllers.auth_controller import password_problems

access_bp = Blueprint("access", __name__)

ADMIN, MANAGER, RECEPTIONIST, STAFF, CASHIER = "administrator", "manager", "receptionist", "staff", "cashier"
EVERYONE = {ADMIN, MANAGER, RECEPTIONIST, STAFF, CASHIER}

# module (blueprint name) -> roles allowed to open it
PERMISSIONS = {
    "dashboard": EVERYONE,
    "auth": EVERYONE,
    # Manager: reports, staff, services
    "categories": {ADMIN, MANAGER},
    "services": {ADMIN, MANAGER},
    "staff": {ADMIN, MANAGER},
    "courses": {ADMIN, MANAGER},
    "reports": {ADMIN, MANAGER},
    # Receptionist: customers, appointments
    "customers": {ADMIN, RECEPTIONIST},
    "history": {ADMIN, RECEPTIONIST},
    "appointments": {ADMIN, RECEPTIONIST},
    "appt_services": {ADMIN, RECEPTIONIST},
    "calendar": {ADMIN, RECEPTIONIST},
    # Staff: assigned appointments/services
    "processing": {ADMIN, STAFF},
    # Integration helpers used by the booking form (Lab 31)
    "integration": {ADMIN, RECEPTIONIST},
    # Cashier: billing and payments
    "billing": {ADMIN, CASHIER},
    "payments": {ADMIN, CASHIER},
    "receipts": {ADMIN, CASHIER},
    # Lab 40: every participant fills in the acceptance test (results: admin only)
    "uat": EVERYONE,
}

# Role names that mean the same thing
ROLE_ALIASES = {
    "admin": ADMIN, "administrator": ADMIN,
    "manager": MANAGER,
    "receptionist": RECEPTIONIST, "front desk": RECEPTIONIST, "frontdesk": RECEPTIONIST,
    "staff": STAFF, "stylist": STAFF, "service provider": STAFF,
    "cashier": CASHIER,
}


def role_key(user):
    name = (user.role.role_name if user is not None and user.role else "").strip().lower()
    return ROLE_ALIASES.get(name, name)


def can(module):
    """True if the logged-in user's role may open this module."""
    user = g.get("user")
    if user is None:
        return False
    role = role_key(user)
    if module == "my_appointments":
        return role == STAFF
    if role == ADMIN:
        return True
    if module == "users":
        return False
    return role in PERMISSIONS.get(module, set())   # unknown module -> administrator only


def roles_required(*roles):
    """Decorator for routes in this file."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if role_key(g.user) not in roles:
                return _deny()
            return view(*args, **kwargs)
        return wrapped
    return decorator


def _deny():
    return render_template("access/403.html"), 403


def _staff_owns(view_args):
    """For the Staff role: is this processing page about one of THEIR appointments?"""
    staff_id = g.user.staff_id
    if not staff_id:
        return False
    appointment_id = view_args.get("appointment_id")
    if appointment_id is None and view_args.get("transaction_id") is not None:
        tx = db.session.get(ServiceTransaction, view_args["transaction_id"])
        appointment_id = tx.appointment_id if tx else None
    if appointment_id is None:
        return False
    appt = db.session.get(Appointment, appointment_id)
    return appt is not None and appt.staff_id == staff_id


# ---- runs before every request (after auth has loaded g.user) ----------------

@access_bp.before_app_request
def check_access():
    if g.get("user") is None or request.endpoint in (None, "static"):
        return None
    module = request.blueprint
    if module in (None, "access"):          # routes in this file use @roles_required
        return None

    if not can(module):
        return _deny()

    # Staff may only process their own appointments
    if module == "processing" and role_key(g.user) == STAFF:
        if not _staff_owns(request.view_args or {}):
            if request.endpoint.endswith(".index"):
                return redirect(url_for("access.my_appointments"))
            return _deny()
    return None


@access_bp.app_context_processor
def inject_can():
    return {"can": can, "user_role": role_key(g.get("user")) if g.get("user") else ""}


# ---- Staff: My Appointments ----------------------------------------------------

@access_bp.route("/my/appointments")
@roles_required(STAFF, ADMIN)
def my_appointments():
    staff = db.session.get(Staff, g.user.staff_id) if g.user.staff_id else None
    appointments = []
    if staff:
        appointments = (
            Appointment.query.filter_by(staff_id=staff.staff_id)
            .order_by(Appointment.appointment_date.desc(), Appointment.appointment_time.desc())
            .all()
        )
    return render_template("access/my_appointments.html", staff=staff, appointments=appointments)


# ---- Administrator: user accounts ---------------------------------------------

def _user_form_options():
    return {
        "roles": UserRole.query.order_by(UserRole.role_id).all(),
        "staff_list": Staff.query.order_by(Staff.full_name).all(),
    }


def _read_user_form(form, user=None):
    errors = []
    username = (form.get("username") or "").strip()
    password = form.get("password") or ""
    role_raw = form.get("role_id") or ""
    staff_raw = form.get("staff_id") or ""
    status = form.get("status") or "active"

    if not username:
        errors.append("Username is required.")
    elif len(username) > 50:
        errors.append("Username must be 50 characters or less.")
    else:
        dup = User.query.filter(db.func.lower(User.username) == username.lower())
        if user:
            dup = dup.filter(User.user_id != user.user_id)
        if dup.first():
            errors.append(f"Username '{username}' is already taken.")

    if user is None or password:
        errors += password_problems(password, username)

    role = db.session.get(UserRole, int(role_raw)) if role_raw.isdigit() else None
    if role is None:
        errors.append("Please choose a role.")

    staff_id = None
    if staff_raw:
        if staff_raw.isdigit() and db.session.get(Staff, int(staff_raw)):
            staff_id = int(staff_raw)
        else:
            errors.append("The selected staff member does not exist.")

    if status not in ("active", "inactive"):
        errors.append("Invalid status.")

    # An administrator must not lock themselves out.
    if user is not None and user.user_id == g.user.user_id:
        if status != "active":
            errors.append("You cannot deactivate your own account.")
        if role is not None and ROLE_ALIASES.get(role.role_name.strip().lower(), "") != ADMIN:
            errors.append("You cannot remove the Administrator role from your own account.")

    return errors, {"username": username, "password": password, "role_id": role.role_id if role else None,
                    "staff_id": staff_id, "status": status}


@access_bp.route("/users")
@roles_required(ADMIN)
def list_users():
    users = User.query.order_by(User.username).all()
    return render_template("access/users.html", users=users)


@access_bp.route("/users/add", methods=["GET", "POST"])
@roles_required(ADMIN)
def add_user():
    if request.method == "POST":
        errors, data = _read_user_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("access/user_form.html", user=None, form=request.form, **_user_form_options())
        db.session.add(User(
            username=data["username"], password_hash=generate_password_hash(data["password"]),
            role_id=data["role_id"], staff_id=data["staff_id"], status=data["status"],
        ))
        db.session.commit()
        flash(f"User {data['username']} created.", "success")
        return redirect(url_for("access.list_users"))
    return render_template("access/user_form.html", user=None, form=None, **_user_form_options())


@access_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@roles_required(ADMIN)
def edit_user(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if request.method == "POST":
        errors, data = _read_user_form(request.form, user)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("access/user_form.html", user=user, form=request.form, **_user_form_options())
        user.username = data["username"]
        user.role_id = data["role_id"]
        user.staff_id = data["staff_id"]
        user.status = data["status"]
        if data["password"]:
            user.password_hash = generate_password_hash(data["password"])
        db.session.commit()
        flash(f"User {user.username} updated.", "success")
        return redirect(url_for("access.list_users"))
    return render_template("access/user_form.html", user=user, form=None, **_user_form_options())


@access_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@roles_required(ADMIN)
def toggle_user(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if user.user_id == g.user.user_id:
        flash("You cannot deactivate your own account.", "error")
    else:
        user.status = "inactive" if user.status == "active" else "active"
        db.session.commit()
        flash(f"{user.username} is now {user.status}.", "success")
    return redirect(url_for("access.list_users"))