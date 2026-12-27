"""
category.py
-----------
ORM model for the 'expense_categories' lookup table.
Seeded with the 7 verified categories from Enterprise Expense Claims CSV.
"""

from sqlalchemy import Boolean, Column, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database.base import Base


class ExpenseCategory(Base):
    __tablename__ = "expense_categories"

    id = Column(Integer, primary_key=True)
    name = Column(String(60), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="true")

    expense_lines = relationship("ExpenseLine", back_populates="category")
