# Project D — Employee Lifecycle & Leave Intelligence

Career portfolio | Public demo | Working prototype v1.0

A Korea-specific HR operations and compliance intelligence prototype, complementary to core HRIS. Built through human-led, AI-assisted development using Python, SQLite and Streamlit. All 400 seed employee records are fictional. Do not enter real personal or confidential information.

## Run

Python 3.12 recommended for cloud deployment.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

Streamlit Community Cloud: connect this GitHub repository, select branch `main`, entrypoint `app.py`, and Python 3.12 in Advanced settings. No secrets required.

## Demo behavior

Each browser session creates a separate temporary SQLite database from the bundled JSON seed. Lifecycle changes are local to that session; Reset demo data starts a fresh session. Changes are not durable. The uploaded local database and Excel workbook are intentionally excluded; the data download is the original fictional JSON seed instead. Simulated roles are not authentication or authorization.

The original 400 employee dataset and calculation modules are preserved. Historical balances are as of 2026-12-31 with partial lifetime coverage. Actual entitlement posting, complete settlement automation, legal verification, production access control and full requirements traceability are not established. Do not use for real employment or payroll decisions.

## Validation

24 automated tests cover existing prototype regression and new database session isolation/reset behavior. Browser-level and cloud deployment testing remain necessary. Temporary workspaces rely on normal Python object cleanup; production resource limits and abnormal termination cleanup are not certified.
