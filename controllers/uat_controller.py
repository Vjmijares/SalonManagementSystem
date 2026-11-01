"""
Laboratory Activity 40 - User Acceptance Testing

Participants: Salon Manager, Receptionist, Stylist, Cashier, System Administrator.

/uat/          Each participant logs in with their own account, does the tasks
               for their role in the real system, ticks the ones that worked,
               rates the system 1-5 on the six criteria (Functionality,
               Usability, Accuracy, Security, Performance, Reliability) and
               says whether they accept it. Submitting again updates their
               evaluation.
/uat/results   (administrator) the UAT evaluation and acceptance results:
               averages per criterion and per role, task pass rate, comments,
               and the final decision.

Acceptance rule
    The system is ACCEPTED when all five roles have evaluated it, every
    participant accepted it, and every criterion averages at least 4.0
    ("Agree"). Otherwise it is NOT YET ACCEPTED, with the reasons listed.
"""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from models.database import db
from models.uat import UATResponse
from controllers.access_controller import (
    ADMIN, CASHIER, MANAGER, RECEPTIONIST, STAFF, role_key, roles_required,
)

uat_bp = Blueprint("uat", __name__, url_prefix="/uat")

PASS_MARK = 4.0

ROLE_LABELS = {
    MANAGER: "Salon Manager",
    RECEPTIONIST: "Receptionist",
    STAFF: "Stylist",
    CASHIER: "Cashier",
    ADMIN: "System Administrator",
}

TASKS = {
    MANAGER: [
        "Add or edit a service and its price",
        "Add or edit a staff member and their working schedule",
        "Generate the daily appointment report",
        "Generate the service sales and revenue reports",
        "Print a report",
    ],
    RECEPTIONIST: [
        "Register a new customer",
        "Check which stylists are free at a date and time",
        "Book an appointment with two services",
        "Reschedule or cancel an appointment",
        "Open a customer's service history",
    ],
    STAFF: [
        "See my appointments in My Appointments",
        "Confirm the customer's arrival",
        "Start and complete each service",
        "Check that the appointment shows Completed",
    ],
    CASHIER: [
        "Open the bill of a completed appointment",
        "Apply a discount and recalculate the total",
        "Record a cash payment and check the change",
        "Print the official receipt",
        "Try to pay the same bill twice (it should be refused)",
    ],
    ADMIN: [
        "Log in and change my password",
        "Create a user account and give it a role",
        "Check that a cashier can't open Customers or Reports",
        "Trace an appointment on the Workflow page",
        "Run the Validation page and check every test passes",
    ],
}

CRITERIA = [
    ("functionality", "Functionality", "The features I need for my job work."),
    ("usability", "Usability", "The system is easy to learn and use."),
    ("accuracy", "Accuracy", "Totals, change, dates and reports are correct."),
    ("security", "Security", "I can only see and change what my role allows."),
    ("performance", "Performance", "Pages open and save quickly."),
    ("reliability", "Reliability", "It worked without errors or lost data."),
]
SCALE = [(1, "Strongly disagree"), (2, "Disagree"), (3, "Neutral"), (4, "Agree"), (5, "Strongly agree")]


def _participant_default():
    user = g.user
    if getattr(user, "staff", None) is not None:
        return user.staff.full_name
    return user.username


@uat_bp.route("/", methods=["GET", "POST"])
def evaluate():
    role = role_key(g.user)
    tasks = TASKS.get(role, TASKS[ADMIN])
    existing = UATResponse.query.filter_by(user_id=g.user.user_id).first()

    if request.method == "POST":
        errors = []
        name = (request.form.get("participant_name") or "").strip()
        if not name:
            errors.append("Please enter your name.")
        ratings = {}
        for key, label, _ in CRITERIA:
            raw = request.form.get(key, "")
            if raw not in {"1", "2", "3", "4", "5"}:
                errors.append(f"Please rate {label}.")
            else:
                ratings[key] = int(raw)
        decision = request.form.get("accepted")
        if decision not in ("yes", "no"):
            errors.append("Please choose whether you accept the system.")
        done = [t for i, t in enumerate(tasks) if request.form.get(f"task_{i}") == "on"]

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("uat/evaluate.html", tasks=tasks, criteria=CRITERIA, scale=SCALE,
                                   role_label=ROLE_LABELS.get(role, role.title()), form=request.form,
                                   existing=existing)

        response = existing or UATResponse(user_id=g.user.user_id)
        response.participant_name = name
        response.role_name = ROLE_LABELS.get(role, role.title())
        response.tasks_done = "\n".join(done)
        response.tasks_total = len(tasks)
        response.tasks_passed = len(done)
        for key, value in ratings.items():
            setattr(response, key, value)
        response.accepted = decision == "yes"
        response.comments = (request.form.get("comments") or "").strip() or None
        if existing is None:
            db.session.add(response)
        db.session.commit()
        flash("Thank you - your acceptance evaluation was saved.", "success")
        return redirect(url_for("uat.evaluate"))

    form = None
    if existing:
        form = {key: str(getattr(existing, key)) for key, _, _ in CRITERIA}
        form.update({
            "participant_name": existing.participant_name,
            "accepted": "yes" if existing.accepted else "no",
            "comments": existing.comments or "",
        })
        done = set((existing.tasks_done or "").split("\n"))
        form.update({f"task_{i}": "on" for i, t in enumerate(tasks) if t in done})
    return render_template("uat/evaluate.html", tasks=tasks, criteria=CRITERIA, scale=SCALE,
                           role_label=ROLE_LABELS.get(role, role.title()),
                           form=form or {"participant_name": _participant_default()},
                           existing=existing)


def _avg(values):
    values = list(values)
    return round(sum(values) / len(values), 2) if values else None


def build_results():
    responses = UATResponse.query.order_by(UATResponse.role_name, UATResponse.created_at).all()

    criteria = []
    for key, label, statement in CRITERIA:
        avg = _avg(getattr(r, key) for r in responses)
        criteria.append({"label": label, "statement": statement, "avg": avg,
                         "passed": avg is not None and avg >= PASS_MARK})

    roles = []
    for role_key_, label in ROLE_LABELS.items():
        rows = [r for r in responses if r.role_name == label]
        roles.append({
            "label": label,
            "count": len(rows),
            "avg": _avg(r.average for r in rows),
            "tasks": f"{sum(r.tasks_passed for r in rows)}/{sum(r.tasks_total for r in rows)}" if rows else "-",
            "accepted": sum(1 for r in rows if r.accepted),
        })

    reasons = []
    missing = [r["label"] for r in roles if r["count"] == 0]
    if missing:
        reasons.append("Not evaluated yet by: " + ", ".join(missing) + ".")
    rejected = [r.participant_name for r in responses if not r.accepted]
    if rejected:
        reasons.append("Did not accept: " + ", ".join(rejected) + ".")
    low = [c["label"] for c in criteria if c["avg"] is not None and not c["passed"]]
    if low:
        reasons.append(f"Below {PASS_MARK:.1f}: " + ", ".join(low) + ".")

    tasks_total = sum(r.tasks_total for r in responses)
    tasks_passed = sum(r.tasks_passed for r in responses)
    return {
        "responses": responses,
        "criteria": criteria,
        "roles": roles,
        "overall": _avg(r.average for r in responses),
        "task_rate": round(100 * tasks_passed / tasks_total, 1) if tasks_total else None,
        "tasks_passed": tasks_passed,
        "tasks_total": tasks_total,
        "accepted": bool(responses) and not reasons,
        "reasons": reasons,
        "pass_mark": PASS_MARK,
    }


@uat_bp.route("/results")
@roles_required(ADMIN)
def results():
    return render_template("uat/results.html", **build_results())
