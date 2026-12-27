"""
test_schema.py
--------------
Purpose:
    Offline unit tests verifying our SQLAlchemy schema strictly matches the
    finalized 10-table design before and after connecting to PostgreSQL.

How to run (from the project root, with .venv activated):
    pytest backend/tests/test_schema.py -v
"""

from pathlib import Path
import sys

from sqlalchemy import Numeric
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
import app.models  # noqa: F401 — register all models


EXPECTED_TABLES = {
    "roles",
    "departments",
    "users",
    "finance_reviewers",
    "expense_categories",
    "budgets",
    "expense_claims",
    "expense_lines",
    "approvals",
    "expense_attachments",
}


def test_exact_ten_approved_tables_exist() -> None:
    assert set(Base.metadata.tables.keys()) == EXPECTED_TABLES


def test_no_excluded_tables_exist() -> None:
    forbidden = {"expense_history", "payments", "notifications", "audit_logs"}
    assert forbidden.isdisjoint(set(Base.metadata.tables.keys()))


def test_money_columns_use_numeric_12_2() -> None:
    money_targets = [
        ("budgets", "allocated_amount"),
        ("expense_claims", "total_amount"),
        ("expense_lines", "amount"),
    ]
    for table_name, col_name in money_targets:
        col = Base.metadata.tables[table_name].c[col_name]
        assert isinstance(col.type, Numeric), f"{table_name}.{col_name} must be Numeric"
        assert col.type.precision == 12
        assert col.type.scale == 2


def test_no_duplicated_approval_columns_in_expense_claims() -> None:
    claim_cols = set(Base.metadata.tables["expense_claims"].c.keys())
    forbidden_cols = {
        "manager_decision",
        "manager_decided_at",
        "rejection_reason",
        "finance_reviewer_id",
        "finance_decision",
        "finance_decided_at",
    }
    assert forbidden_cols.isdisjoint(claim_cols)


def test_circular_fk_handled_safely() -> None:
    manager_col = Base.metadata.tables["departments"].c["manager_user_id"]
    assert manager_col.nullable is True
    fks = list(manager_col.foreign_keys)
    assert len(fks) == 1
    assert fks[0].target_fullname == "users.id"
    assert fks[0].use_alter is True


def test_foreign_key_count_is_thirteen() -> None:
    total_fks = sum(len(tbl.foreign_keys) for tbl in Base.metadata.tables.values())
    assert total_fks == 13


def test_postgresql_ddl_compiles_for_all_tables() -> None:
    dialect = postgresql.dialect()
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=dialect))
        assert f"CREATE TABLE {table.name}" in ddl
