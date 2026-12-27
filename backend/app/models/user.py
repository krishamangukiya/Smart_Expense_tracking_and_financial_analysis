"""
user.py
-------
ORM model for the 'users' table (Admin, Department Managers, and Employees).
Stores bcrypt password hashes — never plaintext passwords.
"""

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    role_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    department_id = Column(
        Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=True
    )
    source_employee_id = Column(Integer, nullable=True, unique=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    job_level = Column(String(40), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    # Relationships
    role = relationship("Role", back_populates="users")
    department = relationship(
        "Department",
        back_populates="users",
        foreign_keys=[department_id],
    )
    submitted_claims = relationship("ExpenseClaim", back_populates="employee")
    approvals_given = relationship("Approval", back_populates="reviewer_user")
    uploaded_attachments = relationship("ExpenseAttachment", back_populates="uploader")
