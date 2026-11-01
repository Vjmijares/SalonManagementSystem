"""
Laboratory Activity 27 - Develop User Login

  /login            Login form (username + password)
  /logout           Ends the session
  /account/password Change your own password

What it covers:
  - Login / Logout
  - Password validation: passwords are stored as secure hashes (never plain
    text) and checked with check_password_hash(); new passwords must be at
    least 8 characters with a letter and a number. Too many wrong passwords
    lock the username for a few minutes.
  - Session management: every page requires a logged-in user, the session
    ends after 30 minutes of inactivity, and expires after 8 hours at most.
  - Account status checking: only accounts with status 'active' can log in,
    and an account deactivated mid-session is logged out on its next click.

Roles (who can open which page) are Laboratory Activity 28.

This is a NEW file with its own blueprint.
"""
import time
from datetime import datetime, timedelta
from urllib.parse import urlparse

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

from models.database import db
from models.models import User

auth_bp = Blueprint("auth", __name__)

IDLE_TIMEOUT = timedelta(minutes=30)   # log out after 30 minutes without a click
MAX_SESSION = timedelta(hours=8)       # log out after 8 hours no matter what
MAX_FAILED = 5                         # wrong passwords before the username is locked
LOCK_SECONDS = 5 * 60                  # how long the lock lasts

# Pages anyone may open without logging in.
PUBLIC_ENDPOINTS = {"auth.login", "static"}

# username -> list of times of recent wrong passwords (kept in memory)
_failed_logins = {}


@auth_bp.record_once
def _configure(state):
    app = state.app
    app.permanent_session_lifetime = MAX_SESSION
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")


# ---- helpers --------------------------------------------------------------

def password_problems(password, username=""):
    """Rules every new password must follow. Returns a list of messages."""
    problems = []
    if len(password) < 8:
        problems.append("Password must be at least 8 characters.")
    if not any(ch.isalpha() for ch in password):
        problems.append("Password must contain at least one letter.")
    if not any(ch.isdigit() for ch in password):
        problems.append("Password must contain at least one number.")
    if username and password.lower() == username.lower():
        problems.append("Password must not be the same as the username.")
    return problems


def _password_matches(user, password):
    try:
        return check_password_hash(user.password_hash, password)
    except (ValueError, TypeError):
        # Not a valid hash (e.g. sample data from Lab 2) - treat as wrong password.
        return False


def _locked_seconds(username):
    now = time.time()
    recent = [t for t in _failed_logins.get(username, []) if now - t < LOCK_SECONDS]
    _failed_logins[username] = recent
    if len(recent) >= MAX_FAILED:
        return int(LOCK_SECONDS - (now - recent[0])) + 1
    return 0


def _safe_next(target):
    """Only allow redirects back into this site after login."""
    if target and urlparse(target).netloc == "" and target.startswith("/"):
        return target
    return None


def _end_session(message=None, category="info"):
    session.clear()
    if message:
        flash(message, category)


# ---- runs before every request ---------------------------------------------

@auth_bp.before_app_request
def load_logged_in_user():
    g.user = None
    user_id = session.get("user_id")

    if user_id is not None:
        now = datetime.utcnow()
        last_seen = session.get("last_seen")
        logged_in_at = session.get("logged_in_at")

        if last_seen and now - datetime.fromisoformat(last_seen) > IDLE_TIMEOUT:
            _end_session("You were logged out after 30 minutes of inactivity.", "error")
        elif logged_in_at and now - datetime.fromisoformat(logged_in_at) > MAX_SESSION:
            _end_session("Your session expired. Please log in again.", "error")
        else:
            user = db.session.get(User, user_id)
            if user is None:
                _end_session()
            elif (user.status or "").lower() != "active":
                _end_session("Your account is no longer active. Contact the administrator.", "error")
            else:
                g.user = user
                session["last_seen"] = now.isoformat()

    if g.user is None and request.endpoint not in PUBLIC_ENDPOINTS and request.endpoint is not None:
        return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))


@auth_bp.app_context_processor
def inject_current_user():
    return {"current_user": g.get("user")}


# ---- routes -------------------------------------------------------------------

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.get("user"):
        return redirect(url_for("dashboard.index"))

    username = ""
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        key = username.lower()

        if not username or not password:
            flash("Please enter your username and password.", "error")
            return render_template("auth/login.html", username=username)

        wait = _locked_seconds(key)
        if wait:
            flash(f"Too many failed attempts. Try again in {wait // 60 + 1} minute(s).", "error")
            return render_template("auth/login.html", username=username)

        user = User.query.filter(db.func.lower(User.username) == key).first()

        if user is None or not _password_matches(user, password):
            _failed_logins.setdefault(key, []).append(time.time())
            left = MAX_FAILED - len(_failed_logins[key])
            msg = "Invalid username or password."
            if 0 < left <= 2:
                msg += f" {left} attempt(s) left before this username is locked for 5 minutes."
            flash(msg, "error")
            return render_template("auth/login.html", username=username)

        if (user.status or "").lower() != "active":
            flash("This account is inactive. Contact the administrator.", "error")
            return render_template("auth/login.html", username=username)

        # success
        _failed_logins.pop(key, None)
        session.clear()
        session.permanent = True
        now = datetime.utcnow().isoformat()
        session["user_id"] = user.user_id
        session["logged_in_at"] = now
        session["last_seen"] = now

        role = user.role.role_name if getattr(user, "role", None) else "user"
        flash(f"Welcome, {user.username}! You are logged in as {role}.", "success")
        return redirect(_safe_next(request.args.get("next")) or url_for("dashboard.index"))

    return render_template("auth/login.html", username=username)


@auth_bp.route("/logout")
def logout():
    _end_session("You have been logged out.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/account/password", methods=["GET", "POST"])
def change_password():
    user = g.user
    if request.method == "POST":
        current = request.form.get("current_password") or ""
        new = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""

        errors = []
        if not _password_matches(user, current):
            errors.append("Current password is incorrect.")
        errors += password_problems(new, user.username)
        if new != confirm:
            errors.append("New password and confirmation do not match.")
        if current and new and current == new:
            errors.append("New password must be different from the current one.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("auth/change_password.html")

        user.password_hash = generate_password_hash(new)
        db.session.commit()
        flash("Password changed successfully.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/change_password.html")
