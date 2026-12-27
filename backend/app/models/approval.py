"""
approval.py
-----------
ORM model for the 'approvals' table.
Primary source of approval and rejection history for both historical CSV audit
records (manager + historical finance) and live Department Manager decisions.
"""

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint("stage IN ('manager', 'finance')", name="ck_approvals_valid_stage"),
        CheckConstraint(
            "decision IN ('approved', 'rejected')", name="ck_approvals_valid_decision"
        ),
        CheckConstraint(
            "(stage = 'manager' AND reviewer_user_id IS NOT NULL AND finance_reviewer_id IS NULL) OR "
            "(stage = 'finance' AND finance_reviewer_id IS NOT NULL AND reviewer_user_id IS NULL)",
            name="ck_approvals_reviewer_matches_stage",
        ),
    )

    id = Column(Integer, primary_key=True)
    claim_id = Column(
        Integer, ForeignKey("expense_claims.id", ondelete="CASCADE"), nullable=False
    )
    reviewer_user_id = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    finance_reviewer_id = Column(
        Integer, ForeignKey("finance_reviewers.id", ondelete="RESTRICT"), nullable=True
    )
    stage = Column(String(20), nullable=False)
    decision = Column(String(20), nullable=False)
    reason = Column(Text, nullable=True)
    decided_at = Column(DateTime, nullable=False)

    # Relationships
    claim = relationship("ExpenseClaim", back_populates="approvals")
    reviewer_user = relationship("User", back_populates="approvals_given")
    finance_reviewer = relationship(
        "FinanceReviewer", back_populates="historical_approvals"
    )
