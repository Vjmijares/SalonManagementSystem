"""
SalonManagementSystem
Entry point for the Flask application.

Laboratory Activity 1 - Set Up the Salon Management System Project
Laboratory Activity 2 - Design and Create the Database
Laboratory Activity 27 - Develop User Login (auth_bp protects every page)
Laboratory Activity 28 - Implement Role-Based Access Control (access_bp)
Laboratory Activity 30 - Integrate Customers and Appointments (integration_bp)
"""
import os

from flask import Flask
from config import Config
from models.database import init_db


def create_app():
    app = Flask(
        __name__,
        template_folder="views",       # Views module
        static_folder="assets",        # Assets module
        static_url_path="/assets",
    )
    app.config.from_object(Config)

    # Connect SQLAlchemy to the PostgreSQL database (see database/schema.sql
    # for the 12-table structure created in Laboratory Activity 2).
    init_db(app)
    with app.app_context():
        from models import models  # noqa: F401 - registers ORM models
        from models import history  # noqa: F401 - Lab 20 history table
        from models import course  # noqa: F401 - Course Management
        from models import uat  # noqa: F401 - Lab 40 acceptance test
        from models import bug  # noqa: F401 - Lab 41 bug tracking

    # Lab 20: automatically record customer service history on every payment.
    import utils.history  # noqa: F401

    # Register controllers (blueprints) here as they are built in later
    # laboratory activities.
    from controllers.dashboard_controller import dashboard_bp
    from controllers.category_controller import category_bp
    from controllers.service_controller import service_bp
    from controllers.customer_controller import customer_bp
    from controllers.staff_controller import staff_bp
    from controllers.appointment_controller import appointment_bp
    from controllers.calendar_controller import calendar_bp
    from controllers.processing_controller import processing_bp
    from controllers.appointment_services_controller import appt_services_bp
    from controllers.billing_controller import billing_bp
    from controllers.payments_controller import payments_bp
    from controllers.receipts_controller import receipts_bp
    from controllers.history_controller import history_bp
    from controllers.reports_controller import reports_bp
    from controllers.course_controller import course_bp
    from controllers.auth_controller import auth_bp
    from controllers.access_controller import access_bp
    from controllers.validation_controller import validation_bp
    from controllers.integration_controller import integration_bp
    from controllers.workflow_controller import workflow_bp
    from controllers.error_controller import errors_bp
    from controllers.uat_controller import uat_bp
    from controllers.bug_controller import bugs_bp
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(category_bp)
    app.register_blueprint(service_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(appointment_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(processing_bp)
    app.register_blueprint(appt_services_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(receipts_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(course_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(access_bp)  # Lab 28 - must come after auth_bp
    app.register_blueprint(validation_bp)  # Lab 35 - after access_bp, before integration_bp
    app.register_blueprint(integration_bp)  # Labs 30+ - after access_bp
    app.register_blueprint(workflow_bp)  # Lab 34 - complete system workflow
    app.register_blueprint(errors_bp)  # Lab 36 - friendly error pages for the whole app
    app.register_blueprint(uat_bp)  # Lab 40 - user acceptance testing
    app.register_blueprint(bugs_bp)  # Lab 41 - bug tracking

    return app


if __name__ == "__main__":
    app = create_app()
    # Lab 36: debug is OFF so users see friendly error pages, not the debugger.
    # To get the debugger while developing, run:  $env:FLASK_DEBUG="1"; python app.py
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", use_reloader=False)