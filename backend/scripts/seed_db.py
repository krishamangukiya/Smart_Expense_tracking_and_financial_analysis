"""
seed_db.py
----------
Purpose:
    Seed PostgreSQL (smart_expense_db) from the cleaned Enterprise Expense Claims
    CSV files in data/enterprise_claims/processed/.

    IMPORTANT:
      - Does NOT touch raw CSVs in data/enterprise_claims/raw/.
      - Does NOT read or import the SpendSense ML dataset.
      - Runs inside a single database transaction (rolls back on any error).
      - Safe to re-run (idempotent): aborts cleanly if data is already seeded.
      - Inserts in exact dependency order to cleanly resolve the circular FK
        between departments.manager_user_id and users.department_id.
      - Resets PostgreSQL sequences for tables inserted with explicit IDs.

How to run (from the project root, with .venv activated):
    python backend/scripts/seed_db.py
"""

from datetime import date, datetime
from decimal import Decimal
import os
from pathlib import Path
import re
import sys

import pandas as pd
from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "enterprise_claims" / "processed"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import SessionLocal
from app.models import (
    Approval,
    Budget,
    Department,
    ExpenseCategory,
    ExpenseClaim,
    ExpenseLine,
    FinanceReviewer,
    Role,
    User,
)
from app.utils.security import hash_password


# Clearly fictional demo password used ONLY for seeded demo accounts.
# Override locally via DEMO_USER_PASSWORD env var if desired.
DEMO_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "DemoPass@123")

# Clearly fictional 2025 annual budgets (source CSVs do not supply budgets).
DEMO_BUDGETS_2025: dict[str, Decimal] = {
    "Engineering": Decimal("50000.00"),
    "Operations": Decimal("25000.00"),
    "Finance": Decimal("20000.00"),
    "Sales": Decimal("20000.00"),
    "Legal": Decimal("20000.00"),
    "Customer Success": Decimal("15000.00"),
    "People": Decimal("18000.00"),
    "Marketing": Decimal("45000.00"),
}

CATEGORY_DESCRIPTIONS: dict[str, str] = {
    "airfare": "Flight tickets and air travel fees.",
    "conference_fee": "Conference and event registration fees.",
    "ground_transport": "Taxi, rideshare, train, or local transit.",
    "hotel": "Lodging and accommodation costs.",
    "meals": "Business meals and per-diem dining.",
    "mileage": "Personal vehicle business mileage reimbursement.",
    "other": "Miscellaneous eligible business expenses.",
}


def slugify_department(name: str) -> str:
    """Convert department name like 'Customer Success' -> 'customer_success'."""
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def split_full_name(full_name: str) -> tuple[str, str]:
    """Split a manager's full name into (first_name, last_name)."""
    parts = full_name.strip().split(" ", 1)
    if len(parts) == 1:
        return parts[0], "Manager"
    return parts[0], parts[1]


def to_decimal(value) -> Decimal:
    """Convert a CSV numeric value safely into Decimal rounded to 2 places."""
    return Decimal(str(value)).quantize(Decimal("0.01"))


def parse_date(value) -> date | None:
    if pd.isna(value):
        return None
    return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()


def parse_datetime(value) -> datetime:
    return datetime.strptime(str(value).strip(), "%Y-%m-%d %H:%M:%S")


def derive_claim_status(row: pd.Series) -> str:
    """
    Map historical CSV workflow columns into the app's single status field:
      - paid_on present -> 'paid'
      - manager or finance rejected -> 'rejected'
      - both approved but unpaid -> 'approved'
      - otherwise -> 'pending'
    """
    if pd.notna(row["paid_on"]):
        return "paid"
    if row["manager_decision"] == "rejected" or row["finance_decision"] == "rejected":
        return "rejected"
    if row["manager_decision"] == "approved" and row["finance_decision"] == "approved":
        return "approved"
    return "pending"


def main() -> None:
    required_csvs = [
        "departments.csv",
        "employees.csv",
        "finance_reviewers.csv",
        "expense_claims.csv",
        "expense_lines.csv",
    ]
    for name in required_csvs:
        path = PROCESSED_DIR / name
        if not path.exists():
            print(f"ERROR: Missing processed CSV: {path}")
            print("Run 'python data_preprocessing/export_clean_data.py' first.")
            sys.exit(1)

    departments_df = pd.read_csv(PROCESSED_DIR / "departments.csv")
    employees_df = pd.read_csv(PROCESSED_DIR / "employees.csv")
    reviewers_df = pd.read_csv(PROCESSED_DIR / "finance_reviewers.csv")
    claims_df = pd.read_csv(PROCESSED_DIR / "expense_claims.csv")
    lines_df = pd.read_csv(PROCESSED_DIR / "expense_lines.csv")

    db = SessionLocal()
    try:
        # Idempotency guard: prevent duplicate seeding on re-run
        if db.query(Role).count() > 0 or db.query(ExpenseClaim).count() > 0:
            print("Database already contains seeded records. Skipping seed to avoid duplicates.")
            return

        print("Seeding PostgreSQL inside a single transaction...")

        # 1. Roles (3 fixed application roles)
        role_objs = [
            Role(id=1, name="admin", description="Manages users, departments, budgets, company-wide expenses and reports."),
            Role(id=2, name="manager", description="Reviews and approves/rejects expenses for their assigned department."),
            Role(id=3, name="employee", description="Submits expenses and views personal expense history."),
        ]
        db.add_all(role_objs)
        db.flush()
        role_id_by_name = {r.name: r.id for r in role_objs}

        # 2. Departments (manager_user_id left NULL initially to break circular FK)
        dept_objs: list[Department] = []
        for _, row in departments_df.iterrows():
            dept_objs.append(
                Department(
                    id=int(row["id"]),
                    name=str(row["name"]),
                    cost_centre=str(row["cost_centre"]),
                    manager_user_id=None,
                    source_manager_name=str(row["manager_name"]),
                )
            )
        db.add_all(dept_objs)
        db.flush()
        dept_by_id = {d.id: d for d in dept_objs}

        # 3. Users: 1 fictional Admin + 8 fictional Department Managers + 118 Employees
        #    (Each account receives its own uniquely salted bcrypt hash.)
        print("  - Hashing demo passwords with bcrypt for 127 accounts...")
        admin_user = User(
            role_id=role_id_by_name["admin"],
            department_id=None,
            source_employee_id=None,
            first_name="System",
            last_name="Admin",
            email="admin@demo.example",
            password_hash=hash_password(DEMO_PASSWORD),
            job_level=None,
            is_active=True,
        )
        db.add(admin_user)

        manager_users_by_dept: dict[int, User] = {}
        for dept in dept_objs:
            first_name, last_name = split_full_name(dept.source_manager_name or "Dept Manager")
            mgr_email = f"manager.{slugify_department(dept.name)}@demo.example"
            mgr_user = User(
                role_id=role_id_by_name["manager"],
                department_id=dept.id,
                source_employee_id=None,
                first_name=first_name,
                last_name=last_name,
                email=mgr_email,
                password_hash=hash_password(DEMO_PASSWORD),
                job_level="manager",
                is_active=True,
            )
            db.add(mgr_user)
            manager_users_by_dept[dept.id] = mgr_user

        emp_user_by_source_id: dict[int, User] = {}
        for _, row in employees_df.iterrows():
            src_id = int(row["id"])
            emp_user = User(
                role_id=role_id_by_name["employee"],
                department_id=int(row["department_id"]),
                source_employee_id=src_id,
                first_name=str(row["first_name"]),
                last_name=str(row["last_name"]),
                email=str(row["email"]).lower(),
                password_hash=hash_password(DEMO_PASSWORD),
                job_level=str(row["job_level"]).lower(),
                is_active=True,
            )
            db.add(emp_user)
            emp_user_by_source_id[src_id] = emp_user
        db.flush()

        # 4. Complete the circular FK: set departments.manager_user_id
        for dept_id, mgr_user in manager_users_by_dept.items():
            dept_by_id[dept_id].manager_user_id = mgr_user.id
        db.flush()

        # 5. Historical finance reviewers (reference only — NOT logins)
        for _, row in reviewers_df.iterrows():
            db.add(
                FinanceReviewer(
                    id=int(row["id"]),
                    first_name=str(row["first_name"]),
                    last_name=str(row["last_name"]),
                    email=str(row["email"]).lower(),
                )
            )
        db.flush()

        # 6. Expense categories (verified 7 categories from expense_lines.csv)
        cat_names = sorted(lines_df["category"].astype(str).str.lower().unique())
        cat_id_by_name: dict[str, int] = {}
        for cat_name in cat_names:
            cat_obj = ExpenseCategory(
                name=cat_name,
                description=CATEGORY_DESCRIPTIONS.get(cat_name),
                is_active=True,
            )
            db.add(cat_obj)
            db.flush()
            cat_id_by_name[cat_name] = cat_obj.id

        # 7. Fictional 2025 annual department budgets
        for dept in dept_objs:
            allocated = DEMO_BUDGETS_2025.get(dept.name, Decimal("25000.00"))
            db.add(
                Budget(
                    department_id=dept.id,
                    fiscal_year=2025,
                    period_start=date(2025, 1, 1),
                    period_end=date(2025, 12, 31),
                    allocated_amount=allocated,
                    notes="Demo annual budget allocation for 2025 (fictional — not provided by source CSV).",
                )
            )
        db.flush()

        # Precompute exact Decimal totals per source claim_id from expense_lines.csv
        line_totals: dict[int, Decimal] = {}
        for _, lrow in lines_df.iterrows():
            cid = int(lrow["claim_id"])
            line_totals[cid] = line_totals.get(cid, Decimal("0.00")) + to_decimal(lrow["amount"])

        # 8. Expense claims (209 rows)
        claim_by_source_id: dict[int, ExpenseClaim] = {}
        for _, row in claims_df.iterrows():
            src_claim_id = int(row["id"])
            src_emp_id = int(row["employee_id"])
            claim_obj = ExpenseClaim(
                source_claim_id=src_claim_id,
                employee_id=emp_user_by_source_id[src_emp_id].id,
                department_id=int(row["department_id"]),
                purpose=str(row["purpose"]).lower(),
                description=None,
                expense_date=parse_date(row["expense_date"]),
                submitted_at=parse_datetime(row["submitted_at"]),
                total_amount=line_totals[src_claim_id],
                status=derive_claim_status(row),
                paid_on=parse_date(row["paid_on"]),
            )
            db.add(claim_obj)
            claim_by_source_id[src_claim_id] = claim_obj
        db.flush()

        # 9. Expense lines (405 rows)
        for _, row in lines_df.iterrows():
            src_claim_id = int(row["claim_id"])
            cat_name = str(row["category"]).lower()
            db.add(
                ExpenseLine(
                    claim_id=claim_by_source_id[src_claim_id].id,
                    line_no=int(row["line_no"]),
                    category_id=cat_id_by_name[cat_name],
                    merchant=str(row["merchant"]),
                    description=None,
                    amount=to_decimal(row["amount"]),
                    receipt_attached=(str(row["receipt_attached"]).lower() == "yes"),
                )
            )
        db.flush()

        # 10. Historical approvals (195 manager + 154 finance = 349 rows)
        mgr_approvals = 0
        fin_approvals = 0
        for _, row in claims_df.iterrows():
            claim_obj = claim_by_source_id[int(row["id"])]

            if row["manager_decision"] in ("approved", "rejected"):
                reason = (
                    str(row["rejection_reason"])
                    if pd.notna(row["rejection_reason"])
                    else None
                )
                db.add(
                    Approval(
                        claim_id=claim_obj.id,
                        reviewer_user_id=manager_users_by_dept[claim_obj.department_id].id,
                        finance_reviewer_id=None,
                        stage="manager",
                        decision=str(row["manager_decision"]),
                        reason=reason,
                        decided_at=parse_datetime(row["manager_decided_at"]),
                    )
                )
                mgr_approvals += 1

            if pd.notna(row["finance_decision"]) and row["finance_decision"] in ("approved", "rejected"):
                db.add(
                    Approval(
                        claim_id=claim_obj.id,
                        reviewer_user_id=None,
                        finance_reviewer_id=int(row["finance_reviewer_id"]),
                        stage="finance",
                        decision=str(row["finance_decision"]),
                        reason=None,  # Source CSV has no finance rejection reason column
                        decided_at=parse_datetime(row["finance_decided_at"]),
                    )
                )
                fin_approvals += 1

        # Sync PostgreSQL sequences for tables where explicit IDs were inserted
        for table_name in ("roles", "departments", "finance_reviewers"):
            db.execute(
                text(
                    f"SELECT setval(pg_get_serial_sequence('{table_name}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table_name}), 1), true);"
                )
            )

        db.commit()

        print("\nSEED COMPLETE — Inserted records:")
        print(f"  - roles              : {len(role_objs)}")
        print(f"  - departments        : {len(dept_objs)} (all manager_user_id linked)")
        print(f"  - users              : {1 + len(manager_users_by_dept) + len(emp_user_by_source_id)} (1 admin, 8 managers, 118 employees)")
        print(f"  - finance_reviewers  : {len(reviewers_df)} (historical reference only)")
        print(f"  - expense_categories : {len(cat_names)}")
        print(f"  - budgets            : {len(dept_objs)} (fictional 2025 demo allocations)")
        print(f"  - expense_claims     : {len(claim_by_source_id)}")
        print(f"  - expense_lines      : {len(lines_df)}")
        print(f"  - approvals          : {mgr_approvals + fin_approvals} ({mgr_approvals} manager + {fin_approvals} historical finance)")
        print("\nSample fictional demo logins (password: DemoPass@123 unless DEMO_USER_PASSWORD was set):")
        print("  - Admin              : admin@demo.example")
        print("  - Engineering Manager: manager.engineering@demo.example")
        print("  - Sample Employee    : " + str(employees_df.iloc[0]["email"]).lower())

    except Exception:
        db.rollback()
        print("ERROR during seeding — transaction rolled back cleanly.")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
