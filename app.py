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

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=False, use_reloader=False)