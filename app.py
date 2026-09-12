"""
SalonManagementSystem
Entry point for the Flask application.

Laboratory Activity 1 - Set Up the Salon Management System Project
Laboratory Activity 2 - Design and Create the Database
"""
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

    # Register controllers (blueprints) here as they are built in later
    # laboratory activities.
    from controllers.dashboard_controller import dashboard_bp
    from controllers.category_controller import category_bp
    from controllers.service_controller import service_bp
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(category_bp)
    app.register_blueprint(service_bp)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, use_reloader=False)
