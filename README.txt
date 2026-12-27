Smart Expense Tracking and Financial Analysis System
MSc project planning repository — update this README as implementation progresses. This file describes the proposed system and must not be read as confirmation that every feature is already implemented.

1. Project Overview
The Smart Expense Tracking and Financial Analysis System is a web-based prototype for a single organization. It is intended to support employee expense submissions, department-manager review, expense history, department budgets, financial dashboards and report generation.

A small machine-learning component suggests an expense category from an expense description. The employee can accept or change the suggestion. The model does not approve or reject expenses.
2. Main Objectives
- Digitize employee expense submission and review.
- Provide role-based access for Admin, Manager and Employee.
- Maintain searchable expense and approval history.
- Monitor department budget allocation and utilization.
- Present monthly, category-wise and department-wise summaries.
- Demonstrate a basic ML expense-category suggestion feature.
3. User Roles
Role	Main responsibilities
Admin	Manage users, departments, categories and budgets; view organization-wide records and reports. Admin also handles finance-related administration in this prototype.
Department Manager	Review claims for the assigned department; approve or reject claims and provide a rejection reason.
Employee	Submit claims, view own claim history and status, and accept or change suggested categories.


There is no separate Finance Manager role in the current scope.
4. Technology Stack
Layer	Planned technology
Frontend	React.js, Vite, HTML, CSS, JavaScript
Backend	Python, FastAPI
Database	PostgreSQL, SQLAlchemy
Database administration	pgAdmin
MLdata processing	Pandas, NumPy, Scikit-learn
ML models	Decision Tree Classifier and Random Forest Classifier
Charts	Recharts (or another selected React chart library)
Report export	ReportLab for PDF and OpenPyXL for Excel, if implemented
API testing	Postman
Developmentversion control	Visual Studio Code, Git, GitHub
Frontend tooling	Node.js and npm (not a NodeExpress backend)


5. Datasets and Their Separate Purposes
The project uses two datasets for different purposes. Do not concatenate them into one dataset.
5.1 Application demonstration data Enterprise Expense Claims
Dataset page httpsdatabasesample.comdatasetsenterprise-expense-claims-and-approval-workflow-audit-log

The previously reviewed dataset description lists these five CSV files
- departments.csv
- employees.csv
- finance_reviewers.csv
- expense_claims.csv
- expense_lines.csv
The previously described dataset contains 746 rows in total, including 118 employees, 8 departments, 6 finance reviewers, 209 expense claims and 405 expense lines. Verify the exact counts and schema against the downloaded files before importing or quoting these figures in the final report.

Purpose
- Seed sample departments and employees.
- Demonstrate claims and expense line items.
- Demonstrate approvalreview history and payment-related information where available.
- Support expense history and financial dashboard examples.
This is samplesynthetic data, not actual company financial information. Create clearly fictional login accounts, role assignments and department budgets if these are not supplied by the source.
5.2 ML training data SpendSense
Dataset repository httpsgithub.comMist54SpendSense

The previously reviewed description identifies approximately 68,000 transaction descriptions with category labels. Verify the downloaded version's exact row count, fields, category distribution, licence and data provenance before model training and academic reporting.

Purpose
- Train an expense-category classifier using transaction descriptions and category labels.
- Compare Decision Tree and Random Forest models.
- Evaluate on held-out test data.
- Save the selected fitted preprocessingmodel pipeline for FastAPI inference.
SpendSense is not the application database. Its records do not supply employee accounts, department approval workflows or budgets.
5.3 Dataset verification checklist
Before implementation, record
- Exact downloaded filenameversion and source URL.
- Licence and permitted academic use.
- Actual row count and column names.
- Missing values and duplicate rows.
- Primaryforeign key fields for relational CSV files.
- Category labels and class distribution for SpendSense.
- Any transformations, exclusions or category mappings.
Do not claim a dataset contains fields or row counts until verified directly from the files.
6. Planned Features
Core application
1. Authentication and role-based access.
2. Employee and department management.
3. Expense claim submission and validation.
4. Receipt attachment upload (if completed).
5. Manager approvalrejection with rejection reason.
6. Expense history with role-based visibility and filters.
7. Department budget allocation and monitoring.
8. Financial dashboards monthly, category-wise and department-wise summaries.
9. PDFExcel report export (depending on implementation time).
ML feature
- Suggest an expense category from the expense description.
- Compare Decision Tree and Random Forest.
- Report accuracy, precision, recall, F1-score, macro-F1 where appropriate, and confusion matrix.
- Let employees accept or override the suggestion.
- Do not use ML for approval, rejection, fraud detection or employee evaluation.
7. Proposed Workflow
1. Employee signs in and opens the expense form.
2. Employee enters description, amount, date and other required information.
3. Frontend calls FastAPI for an ML category suggestion.
4. Employee accepts or changes the category.
5. Backend validates and saves the claim as Pending.
6. The assigned department Manager reviews the claim.
7. Manager approves or rejects it; rejection requires a reason.
8. Backend stores the decision and timestamp.
9. Employee views the updated status in Expense History.
10. Approvedunpaid and paid amounts contribute to committed budget according to the defined budget rule.
11. Admin and Managers view permitted dashboards and reports.
8. Budget Calculation Rules
For the initial prototype
- Committed expenses = approved-but-unpaid expenses + paid expenses.
- Remaining budget = allocated budget − committed expenses.
- Budget utilization (%) = committed expenses ÷ allocated budget × 100, when allocated budget is greater than zero.
- Pending and rejected claims are excluded from committed expenses.
Use PostgreSQL NUMERIC`DECIMAL` for monetary values rather than floating-point columns. Confirm the final status model before coding the calculations.
9. Proposed Database Entities
The final schema must be based on the actual CSV headers and implemented features. Possible entities
- roles
- users
- departments
- expense_categories
- budgets
- expense_claims (or expenses)
- expense_lines (if line-item support is needed)
- expense_attachments (if receipt upload is implemented)
- approvals
- payments
- notifications (optional)
- audit_logs (optional)
Do not create unused tables just to make the schema look larger. Map source CSV identifiers carefully and retain referential integrity. Source finance reviewers should not automatically be treated as application Admins or Managers; define role mappings explicitly.
10. Suggested Repository Structure
Smart-Expense-Tracking
├── frontend
│   ├── public
│   └── src
│       ├── components
│       ├── pages
│       │   ├── auth
│       │   ├── admin
│       │   ├── employee
│       │   └── manager
│       ├── layouts
│       ├── services
│       ├── context
│       ├── hooks
│       ├── utils
│       └── App.jsx
├── backend
│   ├── app
│   │   ├── routers
│   │   ├── models
│   │   ├── schemas
│   │   ├── services
│   │   ├── database
│   │   ├── middleware
│   │   └── main.py
│   ├── uploads
│   └── requirements.txt
├── ml
│   ├── dataset
│   ├── notebooks
│   ├── models
│   ├── preprocessing.py
│   ├── train.py
│   └── predict.py
├── docs
│   ├── diagrams
│   └── screenshots
├── .gitignore
└── README.md
Keep downloaded datasets out of public GitHub repositories unless their licence and repository size permit it. Do not commit .env, database passwords, credentials, private receipts or other sensitive files.
11. Local Development Setup (planned)
Prerequisites
- Python installed.
- Node.js LTS and npm installed.
- PostgreSQL and pgAdmin installed.
- Git installed.
- Visual Studio Code recommended.
Frontend (ViteReact)
cd frontend
npm install
npm run dev
Vite commonly serves the development frontend at httplocalhost5173. Confirm the actual URL shown in the terminal.
Backend (FastAPI)
Create and activate a virtual environment from the project root or backend folder
python -m venv .venv
Windows PowerShell
.venvScriptsActivate.ps1
Install dependencies after creating backendrequirements.txt
pip install -r backendrequirements.txt
Start the API after the FastAPI entry point has been created
uvicorn app.mainapp --reload
Run this command from the backend directory if appmain.py is the chosen entry point. The API address and docs URL will be confirmed by the application configuration.
Database
1. Create a PostgreSQL database for the project using pgAdmin.
2. Configure the connection string in a local .env file.
3. Create tables through the selected SQLAlchemyAlembic workflow or documented SQL scripts.
4. Inspect the CSV files before importing them.
5. Import related tables in dependency order (for example departments before employees, and employees before claims), adjusted to the actual foreign keys.
6. Verify imported row counts and relationships.
Do not copy a sample database connection string or password into a public repository.
12. ML Development Plan
1. Inspect SpendSense data and licence.
2. Check rows, columns, nulls, duplicates and class balance.
3. Select description text as input and category as target, subject to actual schema.
4. Split into training and test sets with a fixed random seed; use stratification when suitable.
5. Build a text preprocessing pipeline, such as TF-IDF followed by a classifier.
6. Train Decision Tree and Random Forest baselines.
7. Compare actual test metrics accuracy, precision, recall, F1-score, macro-F1 and confusion matrix.
8. Select a model based on measured results, not an assumed winner.
9. Save the complete fitted pipeline (preprocessing plus model).
10. Load it in FastAPI and test the prediction endpoint with unseen descriptions.
Do not report fabricated accuracy or claim the model generalizes to real companies. Syntheticpublic data results are limited to the data distribution tested.
13. Security and Privacy Notes
- Hash passwords; never store plaintext passwords.
- Enforce role permissions in backend endpoints.
- Validate user input and uploaded file typessizes.
- Keep secrets in environment variables.
- Do not publish private data or credentials.
- Use only authorized real company data; otherwise use public or fictional demonstration records.
14. Testing Checklist
- [ ] Login works for each role.
- [ ] Role restrictions are enforced by the backend.
- [ ] Employee can submit a valid claim.
- [ ] Invalid amountsdatesrequired fields are rejected.
- [ ] Employee cannot view another employee's claims.
- [ ] Manager sees only assigned department claims.
- [ ] Manager can approve and reject; rejection reason is required.
- [ ] Approval history is preserved.
- [ ] Expense history filters work.
- [ ] Budget formulas match hand-calculated examples.
- [ ] Dashboard totals match database queries.
- [ ] Report export works, if implemented.
- [ ] ML endpoint returns a valid suggested category.
- [ ] Employee can override the suggested category.
- [ ] ML evaluation is based on held-out data and reported honestly.
15. Scope Boundaries
Not included in the current scope real bankingpayment gateway integration, actual reimbursement transfers, multi-company tenancy, forecasting, anomaly detection, fraudrisk scoring, bankruptcy prediction, LLMRAGVLM features, and ML-based approval decisions.
16. Project Status
This README is a planning baseline. Update the status as each feature is implemented and tested. Do not mark a feature complete until it works and has been verified. Keep the SRS, README, screenshots, database schema and final report consistent with the actual implementation.