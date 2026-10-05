"""
Laboratory Activity 20 - Update Customer Service History

Model for the customer_service_history table
(created by database/lab20_customer_service_history.sql).

One row per appointment that has a payment. Rows are written
automatically by utils/history.py - never by hand.
"""
from datetime import datetime
from models.database import db


class CustomerServiceHistory(db.Model):
    __tablename__ = "customer_service_history"

    history_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.customer_id"), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.appointment_id"), nullable=False, unique=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id"))
    customer_name = db.Column(db.String(170), nullable=False)
    service_date = db.Column(db.Date, nullable=False)
    services = db.Column(db.Text, nullable=False)
    staff_name = db.Column(db.String(150))
    amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_status = db.Column(db.String(20), nullable=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    customer = db.relationship("Customer", backref="service_history")
