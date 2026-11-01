"""
Laboratory Activity 41 - Bug Tracking and System Refinement
Model for the bug_reports table (database/migrations/012_add_bug_tracking.sql).
"""
from datetime import date
from models.database import db


class BugReport(db.Model):
    __tablename__ = "bug_reports"

    bug_id = db.Column(db.Integer, primary_key=True)
    bug_code = db.Column(db.String(10), nullable=False, unique=True)
    problem = db.Column(db.Text, nullable=False)
    module = db.Column(db.String(50), nullable=False)
    priority = db.Column(db.String(10), nullable=False)
    status = db.Column(db.String(15), nullable=False, default="Open")
    solution = db.Column(db.Text)
    found_in = db.Column(db.String(60))
    reported_on = db.Column(db.Date, nullable=False, default=date.today)
    fixed_on = db.Column(db.Date)
