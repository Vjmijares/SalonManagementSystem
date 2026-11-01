"""
Laboratory Activity 40 - User Acceptance Testing
Model for the uat_responses table (database/migrations/011_add_uat_responses.sql).
"""
from datetime import datetime
from models.database import db


class UATResponse(db.Model):
    __tablename__ = "uat_responses"

    response_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    participant_name = db.Column(db.String(120), nullable=False)
    role_name = db.Column(db.String(50), nullable=False)
    tasks_done = db.Column(db.Text)
    tasks_total = db.Column(db.Integer, nullable=False, default=0)
    tasks_passed = db.Column(db.Integer, nullable=False, default=0)
    functionality = db.Column(db.SmallInteger, nullable=False)
    usability = db.Column(db.SmallInteger, nullable=False)
    accuracy = db.Column(db.SmallInteger, nullable=False)
    security = db.Column(db.SmallInteger, nullable=False)
    performance = db.Column(db.SmallInteger, nullable=False)
    reliability = db.Column(db.SmallInteger, nullable=False)
    accepted = db.Column(db.Boolean, nullable=False)
    comments = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)

    CRITERIA = ("functionality", "usability", "accuracy", "security", "performance", "reliability")

    @property
    def average(self):
        return sum(getattr(self, c) for c in self.CRITERIA) / len(self.CRITERIA)
