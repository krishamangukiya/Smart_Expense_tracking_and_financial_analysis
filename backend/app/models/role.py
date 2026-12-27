"""
role.py
-------
ORM model for the 'roles' table (3 roles: admin, manager, employee).
"""

from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True)
    name = Column(String(30), nullable=False, unique=True)
    description = Column(Text, nullable=True)

    # One role -> many users
    users = relationship("User", back_populates="role")
