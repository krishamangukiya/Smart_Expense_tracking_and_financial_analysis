"""
validate_data.py
----------------
Purpose:
    Validate the cleaned Enterprise Expense Claims tables BEFORE exporting them
    or designing/seeding PostgreSQL tables.

Checks performed:
    - Primary keys: non-null, unique, positive integers.
    - Unique business keys: department name/cost_centre, employee/reviewer emails.
    - Foreign keys: every referenced ID exists in its parent table.
    - Cross-table consistency: employee department matches claim department,
      line_manager matches department manager_name.
    - Workflow status & null consistency on expense_claims.
    - Date/timestamp chronological order on expense_claims.
    - Line-item integrity: positive amounts, max 2 decimal places, unique
      (claim_id, line_no), every claim has at least 1 line item, receipt_attached
      values are valid.
    - Informational comparisons (e.g., t_manager vs manager_decided_at,
      approved-but-unpaid claims, finance reviewer email overlap).

How to run standalone (from the project root):
    python data_preprocessing/validate_data.py
"""

from decimal import Decimal
import sys
import pandas as pd

from clean_data import clean_all_tables


def add_result(
    results: list[dict], name: str, passed: bool, details: str, level: str = "ERROR"
) -> None:
    """Append one structured validation result."""
    results.append(
        {"name": name, "passed": bool(passed), "level": level, "details": details}
    )


def check_primary_key(
    results: list[dict], df: pd.DataFrame, table_name: str, col: str = "id"
) -> None:
    nulls = int(df[col].isna().sum())
    dupes = int(df[col].duplicated().sum())
    non_pos = int((df[col] <= 0).sum())
    ok = (nulls == 0) and (dupes == 0) and (non_pos == 0)
    add_result(
        results,
        f"PK {table_name}.{col}",
        ok,
        f"rows={len(df)}, nulls={nulls}, duplicates={dupes}, non_positive={non_pos}",
    )


def check_foreign_key(
    results: list[dict],
    child_df: pd.DataFrame,
    child_name: str,
    child_col: str,
    parent_df: pd.DataFrame,
    parent_name: str,
    parent_col: str = "id",
) -> None:
    child_non_null = child_df[child_col].dropna()
    parent_set = set(parent_df[parent_col].dropna().tolist())
    unmatched = sorted(set(child_non_null.tolist()) - parent_set)
    ok = len(unmatched) == 0
    add_result(
        results,
        f"FK {child_name}.{child_col} -> {parent_name}.{parent_col}",
        ok,
        f"checked={len(child_non_null)} non-null value(s), unmatched={len(unmatched)}"
        + (f" {unmatched[:10]}" if unmatched else ""),
    )


def run_all_validations(tables: dict[str, pd.DataFrame]) -> list[dict]:
    """Run all integrity, consistency, and informational checks."""
    results: list[dict] = []

    departments = tables["departments"]
    employees = tables["employees"]
    reviewers = tables["finance_reviewers"]
    claims = tables["expense_claims"]
    lines = tables["expense_lines"]

    # 1. Primary keys
    for name, df in tables.items():
        check_primary_key(results, df, name)

    # 2. Unique business keys
    for label, series in [
        ("departments.name", departments["name"]),
        ("departments.cost_centre", departments["cost_centre"]),
        ("employees.email", employees["email"]),
        ("finance_reviewers.email", reviewers["email"]),
    ]:
        nulls = int(series.isna().sum())
        dupes = int(series.duplicated().sum())
        add_result(
            results,
            f"UNIQUE {label}",
            nulls == 0 and dupes == 0,
            f"nulls={nulls}, duplicates={dupes}",
        )

    # 3. Foreign keys
    check_foreign_key(results, employees, "employees", "department_id", departments, "departments")
    check_foreign_key(results, claims, "expense_claims", "employee_id", employees, "employees")
    check_foreign_key(results, claims, "expense_claims", "department_id", departments, "departments")
    check_foreign_key(
        results, claims, "expense_claims", "finance_reviewer_id", reviewers, "finance_reviewers"
    )
    check_foreign_key(results, lines, "expense_lines", "claim_id", claims, "expense_claims")

    # 4. Cross-table consistency
    emp_dept = employees.set_index("id")["department_id"]
    claim_emp_dept_mismatch = int(
        (claims["department_id"] != claims["employee_id"].map(emp_dept)).sum()
    )
    add_result(
        results,
        "CONSISTENCY claims.department_id == employees.department_id",
        claim_emp_dept_mismatch == 0,
        f"mismatches={claim_emp_dept_mismatch}",
    )

    dept_mgr = departments.set_index("id")["manager_name"]
    emp_mgr_mismatch = int(
        (employees["line_manager"] != employees["department_id"].map(dept_mgr)).sum()
    )
    add_result(
        results,
        "CONSISTENCY employees.line_manager == departments.manager_name",
        emp_mgr_mismatch == 0,
        f"mismatches={emp_mgr_mismatch}",
    )

    claim_mgr_mismatch = int(
        (claims["line_manager"] != claims["department_id"].map(dept_mgr)).sum()
    )
    add_result(
        results,
        "CONSISTENCY claims.line_manager == departments.manager_name",
        claim_mgr_mismatch == 0,
        f"mismatches={claim_mgr_mismatch}",
    )

    # 5. Workflow status & null consistency on expense_claims
    mgr_pending_bad = int(
        ((claims["manager_decision"] == "pending") != claims["manager_decided_at"].isna()).sum()
    )
    add_result(
        results,
        "WORKFLOW manager_decision pending <-> manager_decided_at null",
        mgr_pending_bad == 0,
        f"violations={mgr_pending_bad}",
    )

    mgr_rej_bad = int(
        ((claims["manager_decision"] == "rejected") != claims["rejection_reason"].notna()).sum()
    )
    add_result(
        results,
        "WORKFLOW manager_decision rejected <-> rejection_reason present",
        mgr_rej_bad == 0,
        f"violations={mgr_rej_bad}",
    )

    fin_gate_bad = int(
        ((claims["manager_decision"] != "approved") != claims["finance_decision"].isna()).sum()
    )
    fin_rev_bad = int(
        ((claims["manager_decision"] != "approved") != claims["finance_reviewer_id"].isna()).sum()
    )
    add_result(
        results,
        "WORKFLOW non-manager-approved <-> finance_decision & reviewer null",
        fin_gate_bad == 0 and fin_rev_bad == 0,
        f"finance_decision_violations={fin_gate_bad}, reviewer_id_violations={fin_rev_bad}",
    )

    fin_decided_expected_null = claims["finance_decision"].isna() | (
        claims["finance_decision"] == "pending"
    )
    fin_decided_bad = int(
        (fin_decided_expected_null != claims["finance_decided_at"].isna()).sum()
    )
    add_result(
        results,
        "WORKFLOW finance_decision null/pending <-> finance_decided_at null",
        fin_decided_bad == 0,
        f"violations={fin_decided_bad}",
    )

    paid_without_fin_approval = int(
        (claims["paid_on"].notna() & (claims["finance_decision"] != "approved")).sum()
    )
    approved_but_unpaid = int(
        ((claims["finance_decision"] == "approved") & claims["paid_on"].isna()).sum()
    )
    add_result(
        results,
        "WORKFLOW paid_on requires finance_decision == approved",
        paid_without_fin_approval == 0,
        f"paid_without_approval={paid_without_fin_approval}, "
        f"finance_approved_but_unpaid={approved_but_unpaid}",
    )

    # 6. Date/timestamp chronological checks
    sub_before_exp = int((claims["submitted_at"].dt.date < claims["expense_date"]).sum())
    add_result(
        results,
        "DATES submitted_at >= expense_date",
        sub_before_exp == 0,
        f"violations={sub_before_exp}",
    )

    mgr_rows = claims[claims["manager_decided_at"].notna()]
    mgr_before_sub = int((mgr_rows["manager_decided_at"] < mgr_rows["submitted_at"]).sum())
    add_result(
        results,
        "DATES manager_decided_at >= submitted_at",
        mgr_before_sub == 0,
        f"violations={mgr_before_sub} (checked {len(mgr_rows)} decided rows)",
    )

    fin_rows = claims[claims["finance_decided_at"].notna()]
    fin_before_mgr = int((fin_rows["finance_decided_at"] < fin_rows["manager_decided_at"]).sum())
    add_result(
        results,
        "DATES finance_decided_at >= manager_decided_at",
        fin_before_mgr == 0,
        f"violations={fin_before_mgr} (checked {len(fin_rows)} decided rows)",
    )

    paid_rows = claims[claims["paid_on"].notna()]
    paid_before_fin = int((paid_rows["paid_on"] < paid_rows["finance_decided_at"].dt.date).sum())
    add_result(
        results,
        "DATES paid_on >= finance_decided_at",
        paid_before_fin == 0,
        f"violations={paid_before_fin} (checked {len(paid_rows)} paid rows)",
    )

    # 7. Expense line integrity
    claims_without_lines = sorted(set(claims["id"].tolist()) - set(lines["claim_id"].tolist()))
    lines_per_claim = lines.groupby("claim_id").size()
    add_result(
        results,
        "LINES every claim has >= 1 expense line",
        len(claims_without_lines) == 0,
        f"claims_without_lines={len(claims_without_lines)}, "
        f"min={lines_per_claim.min()}, max={lines_per_claim.max()}",
    )

    dup_claim_lineno = int(lines.duplicated(subset=["claim_id", "line_no"]).sum())
    add_result(
        results,
        "LINES unique (claim_id, line_no)",
        dup_claim_lineno == 0,
        f"duplicates={dup_claim_lineno}",
    )

    non_positive_amt = int((lines["amount"] <= 0).sum())
    bad_decimals = sum(
        1
        for val in lines["amount"]
        if Decimal(str(val)).as_tuple().exponent < -2
    )
    add_result(
        results,
        "LINES amount > 0 and max 2 decimals",
        non_positive_amt == 0 and bad_decimals == 0,
        f"non_positive={non_positive_amt}, >2_decimals={bad_decimals}, "
        f"total={lines['amount'].sum():.2f}",
    )

    invalid_receipts = sorted(set(lines["receipt_attached"].unique()) - {"yes", "no"})
    add_result(
        results,
        "LINES receipt_attached in {'yes', 'no'}",
        len(invalid_receipts) == 0,
        f"invalid={invalid_receipts}, counts={lines['receipt_attached'].value_counts().to_dict()}",
    )

    # 8. Informational observations (never cause failure)
    t_mgr_eq = int(
        (mgr_rows["t_manager"] == mgr_rows["manager_decided_at"]).sum()
    )
    t_fin_eq = int(
        (fin_rows["t_finance"] == fin_rows["finance_decided_at"]).sum()
    )
    t_pay_eq = int((paid_rows["t_payout"] == paid_rows["paid_on"]).sum())
    add_result(
        results,
        "INFO t_* columns vs actual decision/payout columns",
        True,
        f"t_manager==manager_decided_at: {t_mgr_eq}/{len(mgr_rows)}, "
        f"t_finance==finance_decided_at: {t_fin_eq}/{len(fin_rows)}, "
        f"t_payout==paid_on: {t_pay_eq}/{len(paid_rows)}",
        level="INFO",
    )

    reviewer_overlap = set(reviewers["email"]).intersection(set(employees["email"]))
    add_result(
        results,
        "INFO finance_reviewers vs employees email overlap",
        True,
        f"overlapping_emails={len(reviewer_overlap)}",
        level="INFO",
    )

    return results


def format_validation_report(results: list[dict]) -> tuple[str, int]:
    """Return printable report text and count of failed ERROR checks."""
    lines_out = [
        "=" * 80,
        "ENTERPRISE EXPENSE CLAIMS — DATA VALIDATION REPORT",
        "=" * 80,
    ]
    failed = 0
    for r in results:
        if r["level"] == "INFO":
            tag = "[INFO]"
        elif r["passed"]:
            tag = "[PASS]"
        else:
            tag = "[FAIL]"
            failed += 1
        lines_out.append(f"{tag:<6} {r['name']} — {r['details']}")

    lines_out.append("-" * 80)
    passed_checks = sum(1 for r in results if r["level"] == "ERROR" and r["passed"])
    total_checks = sum(1 for r in results if r["level"] == "ERROR")
    lines_out.append(
        f"RESULT: {passed_checks}/{total_checks} required checks passed, {failed} failed."
    )
    lines_out.append("=" * 80)
    return "\n".join(lines_out), failed


def main() -> None:
    tables, _ = clean_all_tables()
    results = run_all_validations(tables)
    report_text, failed = format_validation_report(results)
    print(report_text)
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
