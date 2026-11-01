"""
Exam Case - Course Management (CRUD)

Model for the courses table (database/migrations/006_add_courses.sql).
"""
from datetime import datetime
from models.database import db


class Course(db.Model):
    __tablename__ = "courses"

    course_id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), nullable=False, unique=True)
    course_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def label(self):
        return f"{self.course_code} - {self.course_name}"
