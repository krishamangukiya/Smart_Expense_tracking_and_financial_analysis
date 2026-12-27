"""
models package
--------------
Imports all 10 ORM models so SQLAlchemy registers every table in Base.metadata.
"""

from app.models.role import Role
from app.models.department import Department
from app.models.user import User
from app.models.finance_reviewer import FinanceReviewer
from app.models.category import ExpenseCategory
from app.models.budget import Budget
from app.models.expense import ExpenseClaim, ExpenseLine
from app.models.approval import Approval
from app.models.attachment import ExpenseAttachment

__all__ = [
    "Role",
    "Department",
    "User",
    "FinanceReviewer",
    "ExpenseCategory",
    "Budget",
    "ExpenseClaim",
    "ExpenseLine",
    "Approval",
    "ExpenseAttachment",
]
