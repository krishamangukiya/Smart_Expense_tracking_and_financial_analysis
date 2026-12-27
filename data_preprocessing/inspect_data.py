"""
inspect_data.py
---------------
Purpose:
    Inspect all raw CSV files in data/enterprise_claims/raw/ WITHOUT modifying them.
    This helps us verify the actual schema, row counts, data types, missing values,
    duplicate rows, and possible key relationships before cleaning or designing
    PostgreSQL tables.

How to run (from the project root folder):
    python data_preprocessing/inspect_data.py
"""

from pathlib import Path
import pandas as pd


# Locate the raw dataset folder relative to this script's position.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "enterprise_claims" / "raw"


def get_short_label(filename: str) -> str:
    """Turn a long exported CSV filename into a short readable label."""
    stem = Path(filename).stem
    if "-csv-" in stem:
        return stem.split("-csv-", 1)[1]
    return stem


def inspect_single_csv(csv_path: Path) -> tuple[str, pd.DataFrame]:
    """Load one CSV file and print a summary of its structure and data quality."""
    label = get_short_label(csv_path.name)
    # Load as CSV with default parsing; keep_default_na=True treats empty cells as NaN.
    df = pd.read_csv(csv_path)

    print("=" * 80)
    print(f"TABLE LABEL : {label}")
    print(f"FILE NAME   : {csv_path.name}")
    print(f"FILE SIZE   : {csv_path.stat().st_size} bytes")
    print(f"SHAPE       : {df.shape[0]} rows x {df.shape[1]} columns")
    print("-" * 80)

    print("Columns, Data Types, Nulls, Whitespace-only Blanks, Unique Values:")
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        unique_count = int(df[col].nunique(dropna=True))

        # Check for strings that look empty (e.g., "" or "   ").
        if df[col].dtype == "object":
            blank_count = int(
                df[col].dropna().astype(str).str.strip().eq("").sum()
            )
        else:
            blank_count = 0

        print(
            f"  - {col:<28} | dtype: {str(df[col].dtype):<8} | "
            f"nulls: {null_count:<4} | blanks: {blank_count:<4} | "
            f"unique: {unique_count}"
        )

    dup_count = int(df.duplicated().sum())
    print(f"\nExact duplicate rows: {dup_count}")

    print("\nFirst 3 rows:")
    print(df.head(3).to_string(index=False))

    # Show distinct values for small categorical/status-like text columns.
    small_cat_cols = [
        col
        for col in df.columns
        if df[col].dtype == "object" and 1 <= df[col].nunique(dropna=True) <= 15
    ]
    if small_cat_cols:
        print("\nDistinct values (text columns with <= 15 unique values):")
        for col in small_cat_cols:
            values = df[col].value_counts(dropna=False).to_dict()
            print(f"  - {col}: {values}")

    # Show min/max for numeric columns.
    num_cols = df.select_dtypes(include=["number"]).columns.tolist()
    if num_cols:
        print("\nNumeric column ranges:")
        for col in num_cols:
            print(
                f"  - {col}: min={df[col].min()}, max={df[col].max()}, "
                f"sum={df[col].sum()}"
            )

    print()
    return label, df


def inspect_shared_columns(tables: dict[str, pd.DataFrame]) -> None:
    """
    Compare columns that appear in more than one table to verify
    possible primary-key / foreign-key relationships directly from the data.
    """
    print("=" * 80)
    print("SHARED COLUMN & POSSIBLE KEY OVERLAP CHECK")
    print("=" * 80)

    col_to_tables: dict[str, list[str]] = {}
    for table_name, df in tables.items():
        for col in df.columns:
            col_to_tables.setdefault(col, []).append(table_name)

    shared_cols = {c: t for c, t in col_to_tables.items() if len(t) > 1}
    if not shared_cols:
        print("No exact column names are shared across tables.")
        return

    for col, table_list in sorted(shared_cols.items()):
        print(f"\nColumn '{col}' appears in: {', '.join(table_list)}")
        for table_name in table_list:
            series = tables[table_name][col]
            total = len(series)
            non_null = int(series.notna().sum())
            unique = int(series.nunique(dropna=True))
            is_pk_candidate = (non_null == total) and (unique == total)
            print(
                f"  - {table_name}: non-null={non_null}/{total}, "
                f"unique={unique}, unique_and_complete={is_pk_candidate}"
            )

        # Check value inclusion between every ordered pair where one side is unique.
        for parent in table_list:
            parent_series = tables[parent][col].dropna()
            if parent_series.nunique() != len(tables[parent]):
                continue
            parent_set = set(parent_series.unique())
            for child in table_list:
                if child == parent:
                    continue
                child_values = set(tables[child][col].dropna().unique())
                missing_in_parent = child_values - parent_set
                print(
                    f"    Overlap check ({child}.{col} -> {parent}.{col}): "
                    f"{len(missing_in_parent)} unmatched non-null value(s)"
                )


def main() -> None:
    if not RAW_DATA_DIR.exists():
        raise FileNotFoundError(f"Raw data folder not found: {RAW_DATA_DIR}")

    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))
    if not csv_files:
        print(f"No CSV files found in {RAW_DATA_DIR}")
        return

    print(f"Inspecting {len(csv_files)} CSV file(s) in:\n  {RAW_DATA_DIR}\n")

    tables: dict[str, pd.DataFrame] = {}
    total_rows = 0
    for csv_path in csv_files:
        label, df = inspect_single_csv(csv_path)
        tables[label] = df
        total_rows += len(df)

    inspect_shared_columns(tables)

    print("\n" + "=" * 80)
    print(f"SUMMARY: {len(tables)} tables inspected, {total_rows} total rows across all CSV files.")
    print("NOTE: Raw CSV files were ONLY READ and were NOT modified.")
    print("=" * 80)


if __name__ == "__main__":
    main()
