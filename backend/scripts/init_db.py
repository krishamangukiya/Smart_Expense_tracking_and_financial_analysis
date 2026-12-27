"""
init_db.py
----------
Purpose:
    Test the PostgreSQL connection configured in backend/.env and create all
    10 approved tables using SQLAlchemy metadata.

    Safe to re-run: create_all() creates only missing tables and does NOT drop
    or overwrite existing tables/data.

How to run (from the project root, with .venv activated):
    python backend/scripts/init_db.py
"""

from pathlib import Path
import sys

from sqlalchemy import inspect, text

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import ENV_FILE
from app.database.base import Base
from app.database.connection import engine
import app.models  # noqa: F401 — registers all 10 ORM models in Base.metadata


EXPECTED_TABLES = sorted(Base.metadata.tables.keys())


def main() -> None:
    if not ENV_FILE.exists():
        print(
            f"ERROR: {ENV_FILE} not found.\n"
            "Copy backend/.env.example to backend/.env and set your PostgreSQL password first."
        )
        sys.exit(1)

    print("1. Testing PostgreSQL connection...")
    with engine.connect() as conn:
        version = conn.execute(text("SELECT version();")).scalar_one()
        db_name = conn.execute(text("SELECT current_database();")).scalar_one()
    print(f"   Connected to database: {db_name}")
    print(f"   Server version       : {version}")

    print("\n2. Creating tables (if they do not already exist)...")
    Base.metadata.create_all(bind=engine)

    print("\n3. Verifying tables in PostgreSQL...")
    inspector = inspect(engine)
    actual_tables = sorted(inspector.get_table_names())
    missing = sorted(set(EXPECTED_TABLES) - set(actual_tables))

    for tbl in actual_tables:
        fk_count = len(inspector.get_foreign_keys(tbl))
        print(f"   - {tbl:<22} (foreign keys: {fk_count})")

    if missing:
        print(f"\nERROR: Missing expected tables: {missing}")
        sys.exit(1)

    print(f"\nSUCCESS: All {len(EXPECTED_TABLES)} expected tables are present in '{db_name}'.")


if __name__ == "__main__":
    main()
