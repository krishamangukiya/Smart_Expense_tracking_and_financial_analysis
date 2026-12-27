"""
finance_reviewer.py
-------------------
ORM model for the 'finance_reviewers' table.
Historical reference records imported from finance_reviewers.csv ONLY.
These records are NOT login accounts and do NOT grant Admin/Manager access.
"""

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.database.base import Base


class FinanceReviewer(Base):
    __tablename__ = "finance_reviewers"

    id = Column(Integer, primary_key=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, unique=True)

    # Historical approval audit records linked to this reviewer
    historical_approvals = relationship("Approval", back_populates="finance_reviewer")
