"""
department.py
-------------
ORM model for the 'departments' table.

Design notes:
    - manager_user_id is the authoritative foreign key for application manager
      permissions. It is nullable and uses use_alter=True so SQLAlchemy handles
      the circular FK between departments.manager_user_id and users.department_id
      cleanly during table creation.
    - source_manager_name preserves the raw CSV label for traceability only and
      must NEVER be used for authorization checks.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database.base import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    cost_centre = Column(String(30), nullable=False, unique=True)
    manager_user_id = Column(
        Integer,
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_departments_manager_user_id",
        ),
        nullable=True,
    )
    source_manager_name = Column(String(120), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    # Relationships
    users = relationship(
        "User",
        back_populates="department",
        foreign_keys="User.department_id",
    )
    manager = relationship(
        "User",
        foreign_keys=[manager_user_id],
        post_update=True,
    )
    budgets = relationship("Budget", back_populates="department")
    expense_claims = relationship("ExpenseClaim", back_populates="department")
