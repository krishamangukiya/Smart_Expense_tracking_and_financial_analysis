"""
clean_data.py
-------------
Purpose:
    Load the 5 raw Enterprise Expense Claims CSV files from
    data/enterprise_claims/raw/ and return cleaned pandas DataFrames in memory.
    The original raw CSV files are NEVER modified.

Cleaning steps performed:
    1. Strip leading/trailing whitespace from text columns.
    2. Lowercase email addresses (employees, finance_reviewers).
    3. Lowercase receipt_attached values (expense_lines).
    4. Convert expense_claims.finance_reviewer_id from float64 to nullable Int64
       so IDs stay integers even when rows have missing (null) reviewer IDs.
    5. Parse date and timestamp columns in expense_claims so invalid formats
       are caught immediately.
    6. Remove exact duplicate rows if any exist (reported clearly).
    7. Round/check numeric amount precision (2 decimal places for currency).

How to run standalone (preview cleaning summary without writing files):
    python data_preprocessing/clean_data.py
"""

from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "enterprise_claims" / "raw"

# Exact table keys we expect in data/enterprise_claims/raw/
TABLE_NAMES = [
    "departments",
    "employees",
    "finance_reviewers",
    "expense_claims",
    "expense_lines",
]

# Verified date and datetime columns from inspect_data.py output
CLAIM_DATE_COLS = ["expense_date", "t_payout", "paid_on"]
CLAIM_DATETIME_COLS = [
    "submitted_at",
    "t_manager",
    "t_finance",
    "manager_decided_at",
    "finance_decided_at",
]


def find_raw_csv(table_name: str, raw_dir: Path = RAW_DATA_DIR) -> Path:
    """Locate the raw CSV file for a given logical table name."""
    matches = sorted(raw_dir.glob(f"*-csv-{table_name}.csv"))
    if not matches:
        direct = raw_dir / f"{table_name}.csv"
        if direct.exists():
            return direct
        raise FileNotFoundError(
            f"Could not find raw CSV for table '{table_name}' in {raw_dir}"
        )
    if len(matches) > 1:
        raise ValueError(
            f"Multiple CSV files matched '{table_name}': {[m.name for m in matches]}"
        )
    return matches[0]


def strip_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing spaces on all string (object) columns without turning NaN into 'nan'."""
    df = df.copy()
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].where(df[col].isna(), df[col].astype(str).str.strip())
    return df


def drop_exact_duplicates(df: pd.DataFrame, table_name: str, report: list[str]) -> pd.DataFrame:
    """Drop exact duplicate rows if any are present and log the count."""
    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    removed = before - len(df)
    if removed > 0:
        report.append(f"{table_name}: removed {removed} exact duplicate row(s)")
    else:
        report.append(f"{table_name}: 0 exact duplicate rows found")
    return df


def clean_departments(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    df = strip_text_columns(df)
    df["id"] = df["id"].astype("int64")
    return drop_exact_duplicates(df, "departments", report)


def clean_employees(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    df = strip_text_columns(df)
    df["id"] = df["id"].astype("int64")
    df["department_id"] = df["department_id"].astype("int64")
    df["email"] = df["email"].str.lower()
    df["job_level"] = df["job_level"].str.lower()
    return drop_exact_duplicates(df, "employees", report)


def clean_finance_reviewers(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    df = strip_text_columns(df)
    df["id"] = df["id"].astype("int64")
    df["email"] = df["email"].str.lower()
    return drop_exact_duplicates(df, "finance_reviewers", report)


def clean_expense_claims(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    df = strip_text_columns(df)

    # Whole-number ID columns (finance_reviewer_id allows nulls -> nullable Int64)
    df["id"] = df["id"].astype("int64")
    df["employee_id"] = df["employee_id"].astype("int64")
    df["department_id"] = df["department_id"].astype("int64")
    df["finance_reviewer_id"] = df["finance_reviewer_id"].astype("Int64")

    # Standardize categorical text values to lowercase
    for col in ["purpose", "manager_decision", "rejection_reason", "finance_decision"]:
        df[col] = df[col].where(df[col].isna(), df[col].str.lower())

    # Parse date columns strictly (raises error on unexpected format)
    for col in CLAIM_DATE_COLS:
        parsed = pd.to_datetime(df[col], format="%Y-%m-%d", errors="raise")
        df[col] = parsed.dt.date

    # Parse datetime columns strictly (raises error on unexpected format)
    for col in CLAIM_DATETIME_COLS:
        df[col] = pd.to_datetime(df[col], format="%Y-%m-%d %H:%M:%S", errors="raise")

    report.append(
        "expense_claims: converted finance_reviewer_id to nullable Int64; "
        "parsed 3 date columns and 5 datetime columns"
    )
    return drop_exact_duplicates(df, "expense_claims", report)


def clean_expense_lines(df: pd.DataFrame, report: list[str]) -> pd.DataFrame:
    df = strip_text_columns(df)
    df["id"] = df["id"].astype("int64")
    df["claim_id"] = df["claim_id"].astype("int64")
    df["line_no"] = df["line_no"].astype("int64")
    df["category"] = df["category"].str.lower()
    df["receipt_attached"] = df["receipt_attached"].str.lower()
    df["amount"] = pd.to_numeric(df["amount"], errors="raise").round(2)
    return drop_exact_duplicates(df, "expense_lines", report)


def clean_all_tables(raw_dir: Path = RAW_DATA_DIR) -> tuple[dict[str, pd.DataFrame], list[str]]:
    """Load and clean all 5 Enterprise Expense Claims tables. Returns (tables, report)."""
    cleaners = {
        "departments": clean_departments,
        "employees": clean_employees,
        "finance_reviewers": clean_finance_reviewers,
        "expense_claims": clean_expense_claims,
        "expense_lines": clean_expense_lines,
    }

    tables: dict[str, pd.DataFrame] = {}
    report: list[str] = []

    for table_name in TABLE_NAMES:
        csv_path = find_raw_csv(table_name, raw_dir)
        raw_df = pd.read_csv(csv_path)
        tables[table_name] = cleaners[table_name](raw_df, report)
        report.append(
            f"{table_name}: loaded from {csv_path.name} -> "
            f"{tables[table_name].shape[0]} rows x {tables[table_name].shape[1]} cols"
        )

    return tables, report


def main() -> None:
    tables, report = clean_all_tables()
    print("=" * 80)
    print("CLEANING SUMMARY (IN MEMORY — NO FILES MODIFIED)")
    print("=" * 80)
    for line in report:
        print(f"  - {line}")
    print("\nVerified dtypes for expense_claims.finance_reviewer_id:",
          tables["expense_claims"]["finance_reviewer_id"].dtype)
    print("Total cleaned rows across 5 tables:", sum(len(df) for df in tables.values()))


if __name__ == "__main__":
    main()
