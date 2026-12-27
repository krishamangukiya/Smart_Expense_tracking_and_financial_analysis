"""
config.py
---------
Purpose:
    Central configuration loader for the FastAPI backend.
    Reads settings from backend/.env (which is gitignored and never committed).
    Falls back to safe defaults for non-secret settings during development/tests.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    app_name: str = "Smart Expense Tracking and Financial Analysis System"
    app_env: str = "development"

    # Loaded from backend/.env; never hardcode real passwords in code.
    database_url: str = "postgresql+psycopg2://postgres:CHANGE_ME@localhost:5432/smart_expense_db"

    jwt_secret_key: str = "CHANGE_THIS_IN_LOCAL_ENV"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    frontend_origin: str = "http://localhost:5173"
    upload_dir: str = "uploads"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
