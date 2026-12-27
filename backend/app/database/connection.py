"""
connection.py
-------------
Purpose:
    Creates the SQLAlchemy database engine and session factory for PostgreSQL.
    Provides get_db() as a FastAPI dependency so every request receives its own
    database session and closes it safely when the request finishes.
"""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings


# pool_pre_ping=True checks that a pooled DB connection is alive before using it.
engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and always close it afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
