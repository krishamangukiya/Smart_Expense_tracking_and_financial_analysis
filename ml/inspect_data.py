"""
inspect_data.py
---------------
Purpose:
    Independently inspect the SpendSense dataset files inside
    ml/dataset/SpendSense-master/Dataset/ WITHOUT modifying them and WITHOUT
    combining them with the Enterprise Expense Claims dataset.

What it verifies directly from the CSV files:
    - Exact filenames, sizes, row counts, and column names.
    - Missing values, whitespace-only blanks, and exact duplicate rows.
    - Duplicate description counts (if a 'description' column exists).
    - Category labels and class distribution (if a 'category' column exists).
    - Conflicting labels (same description mapped to multiple categories).
    - Train vs Test description overlap (to check for data leakage).

How to run (from the project root):
    python ml/inspect_data.py
"""

from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPENDSENSE_DATA_DIR = PROJECT_ROOT / "ml" / "dataset" / "SpendSense-master" / "Dataset"


def inspect_csv(csv_path: Path) -> pd.DataFrame:
    """Print read-only summary for one SpendSense CSV file."""
    df = pd.read_csv(csv_path)
    rel_name = csv_path.relative_to(SPENDSENSE_DATA_DIR)

    print("=" * 80)
    print(f"FILE   : {rel_name}")
    print(f"SIZE   : {csv_path.stat().st_size} bytes")
    print(f"SHAPE  : {df.shape[0]} rows x {df.shape[1]} columns")
    print("-" * 80)

    print("Columns, dtypes, nulls, blanks, unique values:")
    for col in df.columns:
        nulls = int(df[col].isna().sum())
        unique = int(df[col].nunique(dropna=True))
        if df[col].dtype == "object":
            blanks = int(df[col].dropna().astype(str).str.strip().eq("").sum())
        else:
            blanks = 0
        print(
            f"  - {col:<20} | dtype: {str(df[col].dtype):<8} | "
            f"nulls: {nulls:<5} | blanks: {blanks:<5} | unique: {unique}"
        )

    print(f"\nExact duplicate rows: {int(df.duplicated().sum())}")

    if "description" in df.columns:
        desc_norm = df["description"].dropna().astype(str).str.strip().str.lower()
        print(f"Duplicate descriptions (case-insensitive, trimmed): {int(desc_norm.duplicated().sum())}")

    if "category" in df.columns:
        counts = df["category"].value_counts(dropna=False)
        print(f"\nCategories ({len(counts)} unique):")
        for cat, cnt in counts.items():
            pct = (cnt / len(df)) * 100 if len(df) else 0.0
            print(f"  - {str(cat):<24}: {cnt:>6} ({pct:5.2f}%)")

    if "description" in df.columns and "category" in df.columns:
        clean_pairs = df[["description", "category"]].dropna().copy()
        clean_pairs["desc_key"] = clean_pairs["description"].astype(str).str.strip().str.lower()
        cats_per_desc = clean_pairs.groupby("desc_key")["category"].nunique()
        conflicts = int((cats_per_desc > 1).sum())
        print(f"\nDescriptions with >1 conflicting category: {conflicts}")

    print("\nFirst 3 rows:")
    print(df.head(3).to_string(index=False))
    print()
    return df


def main() -> None:
    if not SPENDSENSE_DATA_DIR.exists():
        raise FileNotFoundError(f"SpendSense Dataset folder not found: {SPENDSENSE_DATA_DIR}")

    main_csvs = sorted(SPENDSENSE_DATA_DIR.glob("*.csv"))
    testset_csvs = sorted((SPENDSENSE_DATA_DIR / "Testsets").glob("*.csv"))

    print(f"Inspecting SpendSense dataset folder:\n  {SPENDSENSE_DATA_DIR}\n")

    loaded: dict[str, pd.DataFrame] = {}
    for path in main_csvs:
        loaded[path.name] = inspect_csv(path)

    if testset_csvs:
        print("=" * 80)
        print(f"ADDITIONAL FILES IN Testsets/ ({len(testset_csvs)} files)")
        print("=" * 80)
        for path in testset_csvs:
            df = pd.read_csv(path)
            print(
                f"  - {path.name:<40} | {df.shape[0]:>5} rows x {df.shape[1]} cols | "
                f"columns={list(df.columns)} | nulls={int(df.isna().sum().sum())}"
            )
        print()

    # Check leakage between train.csv and test.csv if both exist
    if "train.csv" in loaded and "test.csv" in loaded:
        train_df = loaded["train.csv"]
        test_df = loaded["test.csv"]
        if "description" in train_df.columns and "description" in test_df.columns:
            train_desc = set(train_df["description"].dropna().astype(str).str.strip().str.lower())
            test_desc = set(test_df["description"].dropna().astype(str).str.strip().str.lower())
            overlap = train_desc.intersection(test_desc)
            print("=" * 80)
            print("TRAIN vs TEST LEAKAGE CHECK (case-insensitive, trimmed description)")
            print("=" * 80)
            print(f"  - Unique descriptions in train.csv : {len(train_desc)}")
            print(f"  - Unique descriptions in test.csv  : {len(test_desc)}")
            print(f"  - Exact overlapping descriptions   : {len(overlap)}")
            print()

    # Check category coverage in train vs test
    if "train.csv" in loaded and "test.csv" in loaded:
        if "category" in loaded["train.csv"].columns and "category" in loaded["test.csv"].columns:
            tr_cats = set(loaded["train.csv"]["category"].dropna().unique())
            te_cats = set(loaded["test.csv"]["category"].dropna().unique())
            print("CATEGORY SET COMPARISON (train.csv vs test.csv):")
            print(f"  - Only in train.csv : {sorted(tr_cats - te_cats)}")
            print(f"  - Only in test.csv  : {sorted(te_cats - tr_cats)}")
            print()

    print("=" * 80)
    print("NOTE: SpendSense files were ONLY READ and were NOT modified or combined")
    print("      with Enterprise Expense Claims.")
    print("=" * 80)


if __name__ == "__main__":
    main()
