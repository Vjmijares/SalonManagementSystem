"""
Database connection setup (SQLAlchemy).

All future models (Services, Customers, Staff, Appointments, etc. -
see Laboratory Activity 2) should import `db` from this module.
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    db.init_app(app)
    return db
