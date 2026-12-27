"""
budget.py
---------
ORM model for the 'budgets' table.
Uses NUMERIC(12, 2) for exact monetary storage and enforces one annual budget
per department per fiscal year.
"""

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("department_id", "fiscal_year", name="uq_budgets_dept_year"),
        CheckConstraint("period_end > period_start", name="ck_budgets_period_order"),
        CheckConstraint("allocated_amount >= 0", name="ck_budgets_allocated_non_negative"),
    )

    id = Column(Integer, primary_key=True)
    department_id = Column(
        Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    fiscal_year = Column(Integer, nullable=False)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    allocated_amount = Column(Numeric(12, 2), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    department = relationship("Department", back_populates="budgets")
