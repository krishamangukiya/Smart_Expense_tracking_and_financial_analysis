"""
verify_db.py
------------
Purpose:
    Run automated integrity checks directly against the live PostgreSQL database
    after running seed_db.py.

Checks performed:
    - Exact row counts across all 10 tables.
    - expense_claims.total_amount == SUM(expense_lines.amount) for every claim.
    - Grand total matches verified CSV sum (154121.38).
    - Every department has a valid manager_user_id with role 'manager' in that dept.
    - All user password_hash values look like bcrypt hashes (no plaintext).
    - Approvals stage counts and claim status distribution.
    - Prints a 2025 department budget utilization summary using README.txt rules.

How to run (from the project root, with .venv activated):
    python backend/scripts/verify_db.py
"""

from decimal import Decimal
from pathlib import Path
import sys

from sqlalchemy import text

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import engine


EXPECTED_COUNTS = {
    "roles": 3,
    "departments": 8,
    "users": 127,
    "finance_reviewers": 6,
    "expense_categories": 7,
    "budgets": 8,
    "expense_claims": 209,
    "expense_lines": 405,
    "approvals": 349,
    "expense_attachments": 0,
}


def main() -> None:
    failures = 0

    def check(label: str, passed: bool, details: str) -> None:
        nonlocal failures
        tag = "[PASS]" if passed else "[FAIL]"
        if not passed:
            failures += 1
        print(f"{tag:<6} {label} — {details}")

    print("=" * 80)
    print("LIVE POSTGRESQL DATABASE VERIFICATION")
    print("=" * 80)

    with engine.connect() as conn:
        # 1. Exact row counts
        for table, expected in EXPECTED_COUNTS.items():
            actual = conn.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar_one()
            check(f"COUNT {table}", actual == expected, f"actual={actual}, expected={expected}")

        # 2. Claim total == SUM(expense_lines.amount)
        mismatches = conn.execute(
            text(
                """
                SELECT COUNT(*) FROM expense_claims c
                LEFT JOIN (
                    SELECT claim_id, COALESCE(SUM(amount), 0) AS line_sum
                    FROM expense_lines
                    GROUP BY claim_id
                ) l ON l.claim_id = c.id
                WHERE c.total_amount <> COALESCE(l.line_sum, 0);
                """
            )
        ).scalar_one()
        check("TOTALS expense_claims.total_amount == SUM(expense_lines.amount)", mismatches == 0, f"mismatches={mismatches}")

        # 3. Grand total matches CSV verified sum
        claim_sum = conn.execute(text("SELECT SUM(total_amount) FROM expense_claims;")).scalar_one()
        line_sum = conn.execute(text("SELECT SUM(amount) FROM expense_lines;")).scalar_one()
        expected_total = Decimal("154121.38")
        check(
            "GRAND TOTAL == 154121.38",
            claim_sum == expected_total and line_sum == expected_total,
            f"claims={claim_sum}, lines={line_sum}",
        )

        # 4. Every department manager_user_id links to a 'manager' user in that same dept
        bad_managers = conn.execute(
            text(
                """
                SELECT COUNT(*) FROM departments d
                LEFT JOIN users u ON u.id = d.manager_user_id
                LEFT JOIN roles r ON r.id = u.role_id
                WHERE d.manager_user_id IS NULL
                   OR r.name <> 'manager'
                   OR u.department_id <> d.id;
                """
            )
        ).scalar_one()
        check("MANAGERS all departments linked to matching manager role user", bad_managers == 0, f"violations={bad_managers}")

        # 5. Password hashes use bcrypt ($2a$/$2b$/$2y$), never plaintext
        bad_hashes = conn.execute(
            text(
                """
                SELECT COUNT(*) FROM users
                WHERE password_hash !~ '^\\$2[aby]\\$[0-9]{2}\\$.+';
                """
            )
        ).scalar_one()
        check("SECURITY all passwords stored as bcrypt hashes", bad_hashes == 0, f"invalid_hashes={bad_hashes}")

        # 6. Approvals stage breakdown
        stage_rows = dict(
            conn.execute(text("SELECT stage, COUNT(*) FROM approvals GROUP BY stage;")).all()
        )
        check(
            "APPROVALS stage counts (manager=195, finance=154)",
            stage_rows.get("manager") == 195 and stage_rows.get("finance") == 154,
            f"counts={stage_rows}",
        )

        # 7. Status breakdown
        status_rows = dict(
            conn.execute(text("SELECT status, COUNT(*) FROM expense_claims GROUP BY status;")).all()
        )
        check(
            "STATUS counts (paid=143, pending=35, rejected=31)",
            status_rows.get("paid") == 143
            and status_rows.get("pending") == 35
            and status_rows.get("rejected") == 31,
            f"counts={status_rows}",
        )

        # 8. Sample 2025 budget utilization summary
        print("\n2025 Department Budget Utilization Summary (committed = approved + paid):")
        print(f"  {'Department':<18} {'Allocated':>12} {'Committed':>12} {'Remaining':>12} {'Util %':>8}")
        budget_rows = conn.execute(
            text(
                """
                SELECT d.name,
                       b.allocated_amount,
                       COALESCE(SUM(CASE WHEN c.status IN ('approved', 'paid') THEN c.total_amount ELSE 0 END), 0) AS committed
                FROM budgets b
                JOIN departments d ON d.id = b.department_id
                LEFT JOIN expense_claims c
                       ON c.department_id = b.department_id
                      AND c.expense_date BETWEEN b.period_start AND b.period_end
                WHERE b.fiscal_year = 2025
                GROUP BY d.name, b.allocated_amount
                ORDER BY d.name;
                """
            )
        ).all()
        for name, allocated, committed in budget_rows:
            remaining = allocated - committed
            util = (committed / allocated * 100) if allocated > 0 else Decimal("0.00")
            print(f"  {name:<18} {allocated:>12.2f} {committed:>12.2f} {remaining:>12.2f} {util:>7.2f}%")

    print("=" * 80)
    if failures > 0:
        print(f"RESULT: FAILED ({failures} check(s) failed).")
        sys.exit(1)
    print("RESULT: ALL DATABASE INTEGRITY CHECKS PASSED.")
    print("=" * 80)


if __name__ == "__main__":
    main()
