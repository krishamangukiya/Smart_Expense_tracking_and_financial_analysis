# Dataset Verification Report

This document records the **verified** schemas, row counts, data quality checks, and limitations of the two datasets used in the **Smart Expense Tracking and Financial Analysis System**.

> **Strict Separation Rule:** The two datasets serve completely different purposes and are **never combined**.
> 1. **Enterprise Expense Claims** → Application demonstration/seed data (PostgreSQL).
> 2. **SpendSense** → Machine Learning category prediction (Scikit-learn) only.

---

## 1. Application Demonstration Data: Enterprise Expense Claims

- **Source URL (listed in `README.txt`):** https://databasesample.com/datasets/enterprise-expense-claims-and-approval-workflow-audit-log
- **Raw location (unchanged originals):** `data/enterprise_claims/raw/`
- **Processed location:** `data/enterprise_claims/processed/`
- **Preprocessing scripts:** `data_preprocessing/inspect_data.py`, `clean_data.py`, `validate_data.py`, `export_clean_data.py`
- **Licence:** Verify and record the permitted academic use from the source page before publishing or distributing raw files.

### 1.1 Verified Files, Row Counts, and Columns

Total across all 5 CSV files: **746 rows**, **0 exact duplicate rows**, **0 whitespace-only blank strings**.

| Table | Raw Filename | Clean Filename | Rows × Cols | Exact Verified Columns |
| :--- | :--- | :--- | ---: | :--- |
| `departments` | `enterprise-expense-claims-and-approval-workflow-audit-log-v1-csv-departments.csv` | `departments.csv` | 8 × 4 | `id`, `name`, `cost_centre`, `manager_name` |
| `employees` | `enterprise-expense-claims-and-approval-workflow-audit-log-v1-csv-employees.csv` | `employees.csv` | 118 × 7 | `id`, `department_id`, `first_name`, `last_name`, `email`, `job_level`, `line_manager` |
| `finance_reviewers` | `enterprise-expense-claims-and-approval-workflow-audit-log-v1-csv-finance_reviewers.csv` | `finance_reviewers.csv` | 6 × 4 | `id`, `first_name`, `last_name`, `email` |
| `expense_claims` | `enterprise-expense-claims-and-approval-workflow-audit-log-v1-csv-expense_claims.csv` | `expense_claims.csv` | 209 × 17 | `id`, `employee_id`, `department_id`, `line_manager`, `purpose`, `expense_date`, `submitted_at`, `t_manager`, `t_finance`, `t_payout`, `manager_decision`, `manager_decided_at`, `rejection_reason`, `finance_reviewer_id`, `finance_decision`, `finance_decided_at`, `paid_on` |
| `expense_lines` | `enterprise-expense-claims-and-approval-workflow-audit-log-v1-csv-expense_lines.csv` | `expense_lines.csv` | 405 × 7 | `id`, `claim_id`, `line_no`, `category`, `merchant`, `amount`, `receipt_attached` |

### 1.2 Verified Key Relationships (0 Unmatched Values)

- **Primary Keys:** `id` is non-null, unique, and positive in all 5 tables.
- **Unique Business Keys:** `departments.name`, `departments.cost_centre`, `employees.email`, `finance_reviewers.email` (0 nulls, 0 duplicates).
- **Foreign Keys:**
  - `employees.department_id` → `departments.id` (118 checked, 0 unmatched)
  - `expense_claims.employee_id` → `employees.id` (209 checked, 0 unmatched)
  - `expense_claims.department_id` → `departments.id` (209 checked, 0 unmatched)
  - `expense_claims.finance_reviewer_id` → `finance_reviewers.id` (175 non-null checked, 0 unmatched)
  - `expense_lines.claim_id` → `expense_claims.id` (405 checked, 0 unmatched)
- **Cross-table Consistency (0 mismatches):**
  - `expense_claims.department_id == employees.department_id`
  - `employees.line_manager == departments.manager_name`
  - `expense_claims.line_manager == departments.manager_name`
- **Overlap Note:** `finance_reviewers.email` and `employees.email` have **0** overlapping values (they are separate fictional records).

### 1.3 Verified Distributions & Workflow Findings

- **Departments (8):** `Engineering`, `Operations`, `Finance`, `Sales`, `Legal`, `Customer Success`, `People`, `Marketing`.
- **Job levels (`employees.job_level`):** `associate` (56), `senior` (29), `lead` (26), `director` (7).
- **Claim purposes (`expense_claims.purpose`):** `client_visit` (67), `sales_trip` (55), `conference` (41), `training` (23), `team_offsite` (23).
- **Manager decisions:** `approved` (175), `rejected` (20), `pending` (14).
- **Rejection reasons (20 non-null, matching the 20 manager-rejected claims):** `missing_receipt` (8), `over_policy` (6), `duplicate_claim` (3), `personal_expense` (3).
- **Finance decisions (34 null for pending/rejected manager claims):** `approved` (143), `pending` (21), `rejected` (11).
- **Payment status:** `paid_on` is populated for all `143` finance-approved claims (`0` approved-but-unpaid, `0` paid-without-approval).
- **Expense line categories (`expense_lines.category`, 7 unique):** `meals` (132), `ground_transport` (93), `hotel` (60), `conference_fee` (33), `airfare` (30), `mileage` (29), `other` (28).
- **Receipt attached (`expense_lines.receipt_attached`):** `yes` (351), `no` (54).
- **Amounts (`expense_lines.amount`):** min `4.0`, max `1477.68`, sum `154121.38`, all positive, max 2 decimal places. Use PostgreSQL `NUMERIC`/`DECIMAL` when importing.
- **Line items per claim:** Every claim (209/209) has 1 to 4 lines; `(claim_id, line_no)` is unique.
- **Raw `t_*` columns observation:** `t_manager == manager_decided_at` (195/195 decided rows), `t_finance == finance_decided_at` (154/154 decided rows), and `t_payout == paid_on` (143/143 paid rows).
- **Date order (0 violations):** `expense_date <= submitted_at <= manager_decided_at <= finance_decided_at <= paid_on`.

### 1.4 Cleaning & Validation Summary

- Validation script result: **30/30 required checks passed, 0 failed** (full log saved at `data/enterprise_claims/processed/validation_summary.txt`).
- Transformations applied in `clean_data.py`: trimmed whitespace, lowercased emails and categorical text, cast `finance_reviewer_id` from `float64` to nullable `Int64`, strictly parsed 3 date columns and 5 datetime columns, rounded `amount` to 2 decimals.
- **Items NOT supplied by source CSVs (must be created explicitly in Phase 2):** login passwords/hashes, application role assignments (`Admin`, `Department Manager`, `Employee`), and department budget allocations.

---

## 2. ML Training Data: SpendSense

- **Source URL (listed in `README.txt`):** https://github.com/Mist54/SpendSense
- **Local location:** `ml/dataset/SpendSense-master/Dataset/`
- **Inspection script:** `ml/inspect_data.py`
- **Licence:** No `LICENSE` file was found inside `ml/dataset/SpendSense-master/`. Verify licence/academic use terms directly on the GitHub repository before final submission.

### 2.1 Verified Files and Counts

| File | Rows × Cols | Exact Columns | Nulls | Exact Dupes | Normalized Dupes* | Conflicting Labels* |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: |
| `transactions-synthetic.csv` | 68,000 × 2 | `description`, `category` | 0 | 22,298 | 26,526 | 6 |
| `train.csv` | 36,554 × 2 | `description`, `category` | 0 | 0 | 2,881 | 1 |
| `test.csv` | 9,138 × 2 | `description`, `category` | 0 | 0 | 181 | 0 |
| `ambiguous.csv` | 5 × 3 | `description`, `categories`, `row_count` | 0 | 0 | 0 | — |
| `sample_input.csv` | 7 × 1 | `description` | 0 | 0 | 0 | — |

*\*Normalized = trimmed and lowercased.*

Additional files inside `Dataset/Testsets/` (6 files, 49 rows each, 0 nulls):
- `spendsense_new_test_data.csv` (`description`)
- `spendsense_new_test_answer_key.csv` (`description`, `expected_category`)
- `spendsense_new_test_data_predictions.csv` (`description`, `predicted_category`, `confidence`)
- `spendsense_us_pattern_test.csv` (`description`)
- `spendsense_us_pattern_answer_key.csv` (`description`, `expected_category`)
- `spendsense_us_pattern_test_predictions.csv` (`description`, `predicted_category`, `confidence`)

### 2.2 Category Distribution (17 Categories)

In `transactions-synthetic.csv` (68,000 rows), all 17 categories are perfectly balanced at **4,000 rows (5.88%)** each:

`Shopping`, `Restaurants`, `Groceries`, `Utilities`, `Transportation`, `Insurance`, `Transfer`, `Travel`, `Personal Care`, `Healthcare`, `Entertainment`, `Subscription`, `Income`, `Education`, `Rent`, `Mortgage`, `Fees`.

In the pre-split `train.csv` and `test.csv`, class sizes vary after deduplication (largest: `Shopping` 8.67%; smallest: `Fees` 2.95%); all 17 categories are present in both splits.

### 2.3 Key ML Inspection Findings

1. **Train/Test Case-Insensitive Overlap (Leakage Finding):** Comparing `train.csv` and `test.csv` after trimming and lowercasing descriptions revealed **1,157 overlapping descriptions**, plus **1** conflicting label inside `train.csv`.
   - **Action for Phase 7:** Build a **fresh, clean, leak-free stratified split** directly from `transactions-synthetic.csv` (normalize descriptions, remove conflicting/ambiguous normalized descriptions and duplicate normalized descriptions, split with fixed `random_state`).
2. **Category Mismatch Between Datasets:**
   - Enterprise Expense Claims uses **7** corporate travel/expense line categories (`meals`, `ground_transport`, `hotel`, `conference_fee`, `airfare`, `mileage`, `other`).
   - SpendSense uses **17** personal/banking transaction categories (`Shopping`, `Restaurants`, etc.).
   - These will **not** be merged silently; in Phase 7 we will agree explicitly on how the ML suggestion is displayed alongside the application's expense category selector.
3. **Synthetic Scope Limitation:** SpendSense contains synthetic `description` and `category` pairs only (no amounts, dates, departments, or employees). Evaluation metrics obtained in Phase 7 will apply only to that held-out synthetic test distribution.
