"""
attachment.py
-------------
ORM model for the 'expense_attachments' table.
Stores metadata for actual receipt files uploaded to backend/uploads/.
"""

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database.base import Base


class ExpenseAttachment(Base):
    __tablename__ = "expense_attachments"
    __table_args__ = (
        CheckConstraint("file_size_bytes > 0", name="ck_attachments_size_positive"),
    )

    id = Column(Integer, primary_key=True)
    claim_id = Column(
        Integer, ForeignKey("expense_claims.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False, unique=True)
    content_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    uploaded_at = Column(DateTime, nullable=False, server_default=func.now())

    # Relationships
    claim = relationship("ExpenseClaim", back_populates="attachments")
    uploader = relationship("User", back_populates="uploaded_attachments")
