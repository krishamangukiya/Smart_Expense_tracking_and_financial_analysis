"""
base.py
-------
Purpose:
    Defines the shared SQLAlchemy DeclarativeBase class inherited by all
    database models so SQLAlchemy tracks all tables in Base.metadata.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all ORM models in the application."""
    pass
