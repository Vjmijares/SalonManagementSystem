"""
Laboratory Activity 41 - Bug Tracking and System Refinement

/bugs/            the bug-tracking table: Bug ID, Problem, Module, Priority,
                  Status, Solution - with filters, a summary and Print
/bugs/add         report a new bug (gets the next ID: B019, B020, ...)
/bugs/<id>/edit   update the status and write the solution

Administrator only ("bugs" is not in the PERMISSIONS map, so
access_controller allows the administrator only).
"""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from models.database import db
from models.bug import BugReport

bugs_bp = Blueprint("bugs", __name__, url_prefix="/bugs")

PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Open", "In Progress", "Fixed", "Closed"]
MODULES = [
    "Login", "Access Control", "Services", "Customers", "Staff", "Appointment", "Processing",
    "Billing", "Payment", "Receipt", "History", "Reports", "Dashboard", "Workflow",
    "Validation", "User Acceptance", "User Interface", "Views", "Database", "Other",
]
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def _next_code():
    numbers = [int(b.bug_code[1:]) for b in BugReport.query.all() if b.bug_code[1:].isdigit()]
    return f"B{(max(numbers) + 1) if numbers else 1:03d}"


def _read_form(form):
    errors = []
    data = {
        "problem": (form.get("problem") or "").strip(),
        "module": (form.get("module") or "").strip(),
        "priority": form.get("priority") or "",
        "status": form.get("status") or "Open",
        "solution": (form.get("solution") or "").strip() or None,
        "found_in": (form.get("found_in") or "").strip() or None,
    }
    if not data["problem"]:
        errors.append("Describe the problem.")
    if not data["module"]:
        errors.append("Choose the module.")
    if data["priority"] not in PRIORITIES:
        errors.append("Choose a priority.")
    if data["status"] not in STATUSES:
        errors.append("Choose a valid status.")
    if data["status"] in ("Fixed", "Closed") and not data["solution"]:
        errors.append("Write the solution before marking the bug Fixed or Closed.")
    return errors, data


@bugs_bp.route("/")
def index():
    status = request.args.get("status", "")
    priority = request.args.get("priority", "")
    module = request.args.get("module", "")

    query = BugReport.query
    if status in STATUSES:
        query = query.filter_by(status=status)
    if priority in PRIORITIES:
        query = query.filter_by(priority=priority)
    if module:
        query = query.filter_by(module=module)
    bugs = sorted(query.all(), key=lambda b: b.bug_code)

    everything = BugReport.query.all()
    summary = {s: sum(1 for b in everything if b.status == s) for s in STATUSES}
    open_high = sum(1 for b in everything if b.priority == "High" and b.status in ("Open", "In Progress"))
    resolved = summary["Fixed"] + summary["Closed"]
    return render_template(
        "bugs/index.html", bugs=bugs, summary=summary, total=len(everything), resolved=resolved,
        open_high=open_high, statuses=STATUSES, priorities=PRIORITIES,
        modules=sorted({b.module for b in everything}), status=status, priority=priority, module=module,
        today=date.today(),
    )


@bugs_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        errors, data = _read_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("bugs/form.html", bug=None, form=request.form, code=_next_code(),
                                   priorities=PRIORITIES, statuses=STATUSES, modules=MODULES)
        bug = BugReport(bug_code=_next_code(), reported_on=date.today(), **data)
        if bug.status in ("Fixed", "Closed"):
            bug.fixed_on = date.today()
        db.session.add(bug)
        db.session.commit()
        flash(f"Bug {bug.bug_code} recorded.", "success")
        return redirect(url_for("bugs.index"))
    return render_template("bugs/form.html", bug=None, form={"status": "Open"}, code=_next_code(),
                           priorities=PRIORITIES, statuses=STATUSES, modules=MODULES)


@bugs_bp.route("/<int:bug_id>/edit", methods=["GET", "POST"])
def edit(bug_id):
    bug = BugReport.query.get_or_404(bug_id)
    if request.method == "POST":
        errors, data = _read_form(request.form)
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("bugs/form.html", bug=bug, form=request.form, code=bug.bug_code,
                                   priorities=PRIORITIES, statuses=STATUSES, modules=MODULES)
        for key, value in data.items():
            setattr(bug, key, value)
        if bug.status in ("Fixed", "Closed"):
            bug.fixed_on = bug.fixed_on or date.today()
        else:
            bug.fixed_on = None
        db.session.commit()
        flash(f"Bug {bug.bug_code} updated - {bug.status}.", "success")
        return redirect(url_for("bugs.index"))
    form = {k: getattr(bug, k) or "" for k in ("problem", "module", "priority", "status", "solution", "found_in")}
    return render_template("bugs/form.html", bug=bug, form=form, code=bug.bug_code,
                           priorities=PRIORITIES, statuses=STATUSES, modules=MODULES)
