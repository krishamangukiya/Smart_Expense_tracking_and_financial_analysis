"""
expense.py
----------
ORM models for 'expense_claims' and 'expense_lines'.

Design notes:
    - expense_claims.status is the single source of truth for current status.
      Approval/rejection decisions live exclusively in the 'approvals' table.
    - expense_claims.department_id is a snapshot of the submitter's department
      at submission time.
    - expense_claims.total_amount and expense_lines.amount use NUMERIC(12, 2).
      Business logic validates that total_amount equals SUM(expense_lines.amount).
    - expense_lines.receipt_attached preserves the historical CSV flag separately
      from actual uploaded files in 'expense_attachments'.
"""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from app.database.base import Base


class ExpenseClaim(Base):
    __tablename__ = "expense_claims"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_expense_claims_total_non_negative"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'paid')",
            name="ck_expense_claims_valid_status",
        ),
    )

    id = Column(Integer, primary_key=True)
    source_claim_id = Column(Integer, nullable=True, unique=True)
    employee_id = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    department_id = Column(
        Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    purpose = Column(String(80), nullable=False)
    description = Column(Text, nullable=True)
    expense_date = Column(Date, nullable=False)
    submitted_at = Column(DateTime, nullable=False, server_default=func.now())
    total_amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), nullable=False, default="pending", server_default="pending")
    paid_on = Column(Date, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    employee = relationship("User", back_populates="submitted_claims")
    department = relationship("Department", back_populates="expense_claims")
    lines = relationship(
        "ExpenseLine", back_populates="claim", cascade="all, delete-orphan"
    )
    approvals = relationship(
        "Approval", back_populates="claim", cascade="all, delete-orphan"
    )
    attachments = relationship(
        "ExpenseAttachment", back_populates="claim", cascade="all, delete-orphan"
    )


class ExpenseLine(Base):
    __tablename__ = "expense_lines"
    __table_args__ = (
        UniqueConstraint("claim_id", "line_no", name="uq_expense_lines_claim_lineno"),
        CheckConstraint("line_no >= 1", name="ck_expense_lines_lineno_positive"),
        CheckConstraint("amount > 0", name="ck_expense_lines_amount_positive"),
    )

    id = Column(Integer, primary_key=True)
    claim_id = Column(
        Integer, ForeignKey("expense_claims.id", ondelete="CASCADE"), nullable=False
    )
    line_no = Column(Integer, nullable=False)
    category_id = Column(
        Integer, ForeignKey("expense_categories.id", ondelete="RESTRICT"), nullable=False
    )
    merchant = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    amount = Column(Numeric(12, 2), nullable=False)
    receipt_attached = Column(Boolean, nullable=False, default=False, server_default="false")

    # Relationships
    claim = relationship("ExpenseClaim", back_populates="lines")
    category = relationship("ExpenseCategory", back_populates="expense_lines")
