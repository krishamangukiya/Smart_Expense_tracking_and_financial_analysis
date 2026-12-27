"""
export_clean_data.py
--------------------
Purpose:
    Run clean_data.py and validate_data.py on the Enterprise Expense Claims
    dataset. If ALL required validation checks pass, export the cleaned tables
    to data/enterprise_claims/processed/ using clean, short CSV filenames.

    The original raw CSV files in data/enterprise_claims/raw/ are NEVER modified.

How to run (from the project root):
    python data_preprocessing/export_clean_data.py
"""

from datetime import datetime
from pathlib import Path
import sys
import pandas as pd

from clean_data import clean_all_tables, TABLE_NAMES
from validate_data import run_all_validations, format_validation_report


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "enterprise_claims" / "processed"


def export_tables(tables: dict[str, pd.DataFrame], output_dir: Path = PROCESSED_DATA_DIR) -> list[str]:
    """Write each cleaned DataFrame to a CSV file and verify exported row counts."""
    output_dir.mkdir(parents=True, exist_ok=True)
    export_log: list[str] = []

    for table_name in TABLE_NAMES:
        df = tables[table_name]
        out_path = output_dir / f"{table_name}.csv"
        df.to_csv(out_path, index=False, encoding="utf-8")

        # Verify written file by reading row count back
        reloaded = pd.read_csv(out_path)
        if len(reloaded) != len(df):
            raise RuntimeError(
                f"Row count mismatch after exporting {out_path.name}: "
                f"expected {len(df)}, got {len(reloaded)}"
            )
        export_log.append(
            f"Exported {out_path.name:<24} -> {len(reloaded)} rows x "
            f"{reloaded.shape[1]} cols ({out_path.stat().st_size} bytes)"
        )

    return export_log


def main() -> None:
    print("Step 1: Cleaning raw Enterprise Expense Claims CSV files...")
    tables, clean_report = clean_all_tables()
    for line in clean_report:
        print(f"  - {line}")

    print("\nStep 2: Running data validation checks...")
    results = run_all_validations(tables)
    validation_text, failed = format_validation_report(results)
    print(validation_text)

    if failed > 0:
        print(
            f"\nABORTED: {failed} validation check(s) failed. "
            "No files were exported to processed/."
        )
        sys.exit(1)

    print("\nStep 3: Exporting cleaned CSV files to processed/...")
    export_log = export_tables(tables)
    for line in export_log:
        print(f"  - {line}")

    # Save a plain-text validation & export summary for viva/report documentation
    summary_path = PROCESSED_DATA_DIR / "validation_summary.txt"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    summary_content = "\n".join(
        [
            f"Exported at: {timestamp}",
            f"Output directory: {PROCESSED_DATA_DIR}",
            "",
            "CLEANING LOG:",
            *[f"  - {line}" for line in clean_report],
            "",
            validation_text,
            "",
            "EXPORT LOG:",
            *[f"  - {line}" for line in export_log],
            "",
            "NOTE: Original CSV files in data/enterprise_claims/raw/ were left untouched.",
        ]
    )
    summary_path.write_text(summary_content, encoding="utf-8")
    print(f"  - Saved summary report -> {summary_path.name}")
    print("\nDONE: All cleaned files exported and verified.")


if __name__ == "__main__":
    main()
