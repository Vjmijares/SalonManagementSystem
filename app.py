"""
SalonManagementSystem
Entry point for the Flask application.

Laboratory Activity 1 - Set Up the Salon Management System Project
"""
from flask import Flask
from config import Config


def create_app():
    app = Flask(
        __name__,
        template_folder="views",       # Views module
        static_folder="assets",        # Assets module
        static_url_path="/assets",
    )
    app.config.from_object(Config)

    # Register controllers (blueprints) here as they are built in later
    # laboratory activities.
    from controllers.dashboard_controller import dashboard_bp
    app.register_blueprint(dashboard_bp)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
