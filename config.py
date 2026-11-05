"""
Application configuration, including the PostgreSQL database connection.

Values are read from environment variables (see .env.example) so real
credentials never get committed to source control.

- On Render (cloud): uses DATABASE_URL (the Neon connection string).
- On your laptop: uses DB_HOST / DB_USER / DB_PASSWORD / DB_NAME from .env.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same folder as this file, regardless of the process's
# working directory (Visual Studio's debugger doesn't always launch with
# the project folder as cwd, which silently breaks a bare load_dotenv()).
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")


def _build_database_uri():
    """Use DATABASE_URL when it is set (Render + Neon); otherwise build the
    local PostgreSQL URL from the DB_* variables."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        # SQLAlchemy needs the driver name; Neon/Render give plain postgres URLs.
        if url.startswith("postgres://"):
            url = "postgresql+psycopg2://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg2://" + url[len("postgresql://"):]
        return url

    host = os.environ.get("DB_HOST", "localhost")
    port = int(os.environ.get("DB_PORT", 5432))
    user = os.environ.get("DB_USER", "postgres")
    password = os.environ.get("DB_PASSWORD", "")
    name = os.environ.get("DB_NAME", "salon_management_system")
    return f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # --- Database connection (PostgreSQL) ---
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", 5432))
    DB_USER = os.environ.get("DB_USER", "postgres")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "salon_management_system")

    SQLALCHEMY_DATABASE_URI = _build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Neon puts the database to sleep when idle; these settings make the app
    # test each connection first and reconnect instead of showing an error.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }