"""
Application configuration, including the PostgreSQL database connection.

Values are read from environment variables (see .env.example) so real
credentials never get committed to source control.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the same folder as this file, regardless of the process's
# working directory (Visual Studio's debugger doesn't always launch with
# the project folder as cwd, which silently breaks a bare load_dotenv()).
load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # --- Database connection (PostgreSQL) ---
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = int(os.environ.get("DB_PORT", 5432))
    DB_USER = os.environ.get("DB_USER", "postgres")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "salon_management_system")

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
