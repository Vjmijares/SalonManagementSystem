"""
Laboratory Activity 36 - Implement Error Handling

Turns every technical error into a friendly page or message:

  Database connection errors  -> "We can't reach the database right now" (503)
  Invalid user input          -> "Some of the information isn't valid" (400)
  Missing records             -> "We couldn't find that record" (404)
  Failed transactions         -> "Nothing was saved, please try again" (500)
  Unauthorized access         -> "You don't have permission" (403) / login (401)
  Duplicate records           -> "That record already exists" (409)

- The database session is always rolled back, so one failed save never
  breaks the next request.
- When a form (POST) fails, the user goes back to the form with a red
  message instead of an error page.
- The full technical details go to logs/errors.log with a short reference
  code; the user only sees the reference code.
- The booking form's JSON calls (/integration/...) get a JSON error.

/errors/  (administrator only) has buttons that safely trigger each kind of
error, so the handling can be demonstrated.

Register this blueprint in app.py, and run the app with debug off (the
debugger page would otherwise replace these friendly pages).
"""
import logging
import os
import uuid
from logging.handlers import RotatingFileHandler

from flask import (
    Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request,
)
from sqlalchemy.exc import DataError, IntegrityError, OperationalError, SQLAlchemyError
from werkzeug.exceptions import HTTPException

from models.database import db

errors_bp = Blueprint("errors", __name__, url_prefix="/errors")

FRIENDLY = {
    400: ("Invalid request", "Some of the information sent isn't valid. Please check the form and try again."),
    401: ("Please log in", "You need to log in to open this page."),
    403: ("Access denied", "Your account doesn't have permission to open this page. Ask an administrator if you need access."),
    404: ("Record not found", "We couldn't find that page or record. It may have been deleted, or the link is wrong."),
    405: ("Action not allowed", "That action can't be done this way. Please use the buttons on the page."),
    409: ("Duplicate record", "That record already exists, so it wasn't saved again."),
    500: ("Something went wrong", "The action couldn't be completed and nothing was saved. Please try again."),
    503: ("Database unavailable", "We can't reach the database right now. Check that PostgreSQL is running, then try again."),
}

# PostgreSQL error codes (https://www.postgresql.org/docs/current/errcodes-appendix.html)
PG_MESSAGES = {
    "23505": (409, "That record already exists (duplicate). Nothing was saved."),
    "23503": (409, "This record is linked to other records, so it can't be saved or deleted."),
    "23502": (400, "A required field is missing. Please fill in every required field."),
    "23514": (400, "One of the values isn't allowed (for example a negative price). Nothing was saved."),
    "22001": (400, "One of the entries is too long. Please shorten it."),
    "22P02": (400, "One of the entries has the wrong format (for example letters in a number field)."),
    "22003": (400, "One of the numbers is too large."),
    "22007": (400, "One of the dates or times isn't valid."),
    "22008": (400, "One of the dates or times is out of range."),
}


# ---- helpers ------------------------------------------------------------------------

def _setup_log(app):
    if getattr(app, "_error_log_ready", False):
        return
    os.makedirs("logs", exist_ok=True)
    handler = RotatingFileHandler("logs/errors.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setLevel(logging.ERROR)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    app.logger.addHandler(handler)
    app._error_log_ready = True


def _rollback():
    try:
        db.session.rollback()
    except Exception:                       # the connection itself may be gone
        pass


def _log(error):
    """Write the technical details to logs/errors.log and return a short reference."""
    reference = uuid.uuid4().hex[:8].upper()
    _setup_log(current_app)
    current_app.logger.error(
        "ref=%s %s %s -> %s", reference, request.method, request.path, error, exc_info=error
    )
    return reference


def _wants_json():
    return request.path.startswith("/integration/") or request.accept_mimetypes.best == "application/json"


def _respond(code, message=None, reference=None, back_to_form=True):
    """Friendly answer: JSON for API calls, back-to-form for a POST, else an error page."""
    title, default = FRIENDLY.get(code, FRIENDLY[500])
    message = message or default
    if _wants_json():
        return jsonify({"error": title, "message": message, "reference": reference}), code
    if back_to_form and request.method == "POST" and code in (400, 409, 500) and request.referrer:
        flash(message + (f" (Reference: {reference})" if reference else ""), "error")
        return redirect(request.referrer)
    return render_template("errors/error.html", code=code, title=title, message=message,
                           reference=reference), code


def _pg_code(error):
    orig = getattr(error, "orig", None)
    return getattr(orig, "pgcode", None) or getattr(getattr(orig, "diag", None), "sqlstate", None)


# ---- handlers (registered for the whole app) ----------------------------------------

@errors_bp.app_errorhandler(OperationalError)
def database_unavailable(error):
    """Database connection errors: PostgreSQL stopped, wrong password, network..."""
    _rollback()
    reference = _log(error)
    return _respond(503, reference=reference, back_to_form=False)


@errors_bp.app_errorhandler(IntegrityError)
def integrity_error(error):
    """Duplicate records and other database rules (unique, foreign key, not null, check)."""
    _rollback()
    code, message = PG_MESSAGES.get(_pg_code(error), (409, None))
    if message is None:
        text = str(getattr(error, "orig", error)).lower()
        if "unique" in text or "duplicate" in text:
            message = PG_MESSAGES["23505"][1]
        elif "foreign key" in text:
            message = PG_MESSAGES["23503"][1]
        else:
            code, message = 400, "The information couldn't be saved because it breaks a database rule."
    return _respond(code, message, reference=_log(error))


@errors_bp.app_errorhandler(DataError)
def data_error(error):
    """Invalid user input that reached the database (wrong format, too long, out of range)."""
    _rollback()
    code, message = PG_MESSAGES.get(_pg_code(error), (400, None))
    return _respond(code, message, reference=_log(error))


@errors_bp.app_errorhandler(SQLAlchemyError)
def failed_transaction(error):
    """Any other database failure: the transaction is cancelled and nothing is saved."""
    _rollback()
    return _respond(500, "The transaction failed and nothing was saved. Please try again.", reference=_log(error))


@errors_bp.app_errorhandler(ValueError)
def invalid_input(error):
    """Invalid user input that a controller didn't catch (e.g. int('abc'))."""
    _rollback()
    return _respond(400, reference=_log(error))


@errors_bp.app_errorhandler(HTTPException)
def http_error(error):
    """404 missing records, 403 unauthorized, 400, 405 ..."""
    if error.code is None or error.code < 400:
        return error
    if error.code >= 500:
        _rollback()
        return _respond(error.code, reference=_log(error), back_to_form=False)
    return _respond(error.code, back_to_form=False)


@errors_bp.app_errorhandler(Exception)
def unexpected_error(error):
    """Anything else: never show a stack trace to the user."""
    if isinstance(error, HTTPException):
        return http_error(error)
    _rollback()
    return _respond(500, reference=_log(error))


# ---- demonstration page (administrator only) -----------------------------------------

class _FakePgError(Exception):
    def __init__(self, pgcode, text):
        super().__init__(text)
        self.pgcode = pgcode


DEMOS = [
    ("database", "Database connection error", "PostgreSQL can't be reached."),
    ("input", "Invalid user input", "Letters typed where a number is expected."),
    ("missing", "Missing record", "Opening an appointment that doesn't exist."),
    ("transaction", "Failed transaction", "A save fails halfway through."),
    ("unauthorized", "Unauthorized access", "Opening a page your role isn't allowed to see."),
    ("duplicate", "Duplicate record", "Saving a record that already exists."),
]


@errors_bp.route("/")
def index():
    return render_template("errors/demo.html", demos=DEMOS)


@errors_bp.route("/trigger/<kind>", methods=["GET", "POST"])
def trigger(kind):
    """Raises the same kind of error the real modules can raise. Nothing is changed."""
    if kind == "database":
        raise OperationalError("SELECT 1", {}, _FakePgError("08006", "connection to server failed"))
    if kind == "input":
        int("abc")                                          # ValueError
    if kind == "missing":
        from models.models import Appointment
        Appointment.query.get_or_404(999999999)             # 404
    if kind == "transaction":
        raise SQLAlchemyError("simulated failure while saving")
    if kind == "unauthorized":
        abort(403)
    if kind == "duplicate":
        raise IntegrityError("INSERT ...", {}, _FakePgError("23505", "duplicate key value violates unique constraint"))
    abort(404)
