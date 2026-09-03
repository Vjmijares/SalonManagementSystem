"""
Dashboard controller.

Serves the initial homepage/dashboard. Real KPIs (customers, appointments,
today's sales, etc.) are wired in during the Reporting and Dashboard
laboratory activities (21-26).
"""
from flask import Blueprint, render_template

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    placeholder_stats = {
        "customers": 0,
        "appointments_today": 0,
        "todays_sales": 0.00,
    }
    return render_template("dashboard.html", stats=placeholder_stats)
