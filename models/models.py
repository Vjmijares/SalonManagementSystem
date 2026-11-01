"""
SQLAlchemy ORM models for all 12 tables designed in
Laboratory Activity 2 (Database Construction).

These mirror database/schema.sql exactly. Controllers in later
laboratory activities import from here rather than writing raw SQL.
"""
from datetime import datetime
from models.database import db


class ServiceCategory(db.Model):
    __tablename__ = "service_categories"

    category_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    services = db.relationship("Service", backref="category")


class Service(db.Model):
    __tablename__ = "services"

    service_id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("service_categories.category_id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class Customer(db.Model):
    __tablename__ = "customers"

    customer_id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    contact_number = db.Column(db.String(20))
    email = db.Column(db.String(150), unique=True)
    address = db.Column(db.Text)
    date_registered = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")


class Staff(db.Model):
    __tablename__ = "staff"

    staff_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    position = db.Column(db.String(50))
    specialization = db.Column(db.String(50))
    contact_number = db.Column(db.String(20))
    email = db.Column(db.String(150), unique=True)
    hire_date = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="available")

    # Exam Case - Course Management: the course this staff member took
    course_id = db.Column(db.Integer, db.ForeignKey("courses.course_id"))
    course = db.relationship("Course")


class UserRole(db.Model):
    __tablename__ = "users_roles"

    role_id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)

    users = db.relationship("User", backref="role")


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.staff_id"))
    role_id = db.Column(db.Integer, db.ForeignKey("users_roles.role_id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    staff = db.relationship("Staff", backref="user_account")


class Appointment(db.Model):
    __tablename__ = "appointments"

    appointment_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.customer_id"), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.staff_id"), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    appointment_time = db.Column(db.Time, nullable=False)
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    customer = db.relationship("Customer", backref="appointments")
    staff = db.relationship("Staff", backref="appointments")


class AppointmentService(db.Model):
    __tablename__ = "appointment_services"
    __table_args__ = (db.UniqueConstraint("appointment_id", "service_id"),)

    appointment_service_id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.appointment_id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("services.service_id"), nullable=False)
    price_at_booking = db.Column(db.Numeric(10, 2), nullable=False)

    appointment = db.relationship("Appointment", backref="appointment_services")
    service = db.relationship("Service", backref="appointment_services")


class ServiceTransaction(db.Model):
    __tablename__ = "service_transactions"

    transaction_id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.appointment_id"), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.staff_id"), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey("services.service_id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="in_progress")
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)


class Payment(db.Model):
    __tablename__ = "payments"

    payment_id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey("appointments.appointment_id"), nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    discount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    amount_paid = db.Column(db.Numeric(10, 2), nullable=False)
    change_due = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_method = db.Column(db.String(20), nullable=False)
    payment_status = db.Column(db.String(20), nullable=False, default="pending")
    payment_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    appointment = db.relationship("Appointment", backref="payments")


class Receipt(db.Model):
    __tablename__ = "receipts"

    receipt_id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.payment_id"), nullable=False, unique=True)
    receipt_number = db.Column(db.String(30), nullable=False, unique=True)
    issued_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    payment = db.relationship("Payment", backref="receipt", uselist=False)


class Notification(db.Model):
    __tablename__ = "notifications"

    notification_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(30), nullable=False, default="reminder")
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class StaffSchedule(db.Model):
    __tablename__ = "staff_schedules"
    __table_args__ = (db.UniqueConstraint("staff_id", "day_of_week"),)

    schedule_id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.staff_id"), nullable=False)
    day_of_week = db.Column(db.String(10), nullable=False)  # 'Monday'..'Sunday'
    is_working = db.Column(db.Boolean, nullable=False, default=True)
    start_time = db.Column(db.Time, nullable=True)
    end_time = db.Column(db.Time, nullable=True)

    staff = db.relationship("Staff", backref="schedules")


# Make sure the Course model is registered whenever these models are loaded,
# so Staff.course always resolves.
from models.course import Course  # noqa: E402,F401