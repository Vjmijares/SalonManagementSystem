"""
Add this class to your existing models/models.py (same file that already
has ServiceCategory and Service from LA3/LA4).

Laboratory Activity 6 - Develop Customer Registration
"""
from models.database import db
from datetime import datetime


class Customer(db.Model):
    __tablename__ = "customers"

    customer_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=True)
    address = db.Column(db.String(255), nullable=True)
    date_registered = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(10), nullable=False, default="active")  # active / inactive

    def __repr__(self):
        return f"<Customer {self.first_name} {self.last_name}>"
