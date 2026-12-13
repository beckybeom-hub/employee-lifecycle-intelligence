# Build 06 — Integration & Validation
Back up your existing Project_D. Stop Streamlit. Copy app.py, integration_validation.py and README_Build06.md to the existing root. Copy individual files from tests/ into the existing tests/ directory (do not replace the directory). Existing data, config and other modules must remain untouched.

Run `python -m pytest -q` (22 tests in reconstructed environment), then `streamlit run app.py`. Open Integration & Validation. Three checks should pass with two review items for the supplied seed. Local database may differ.

Actual test output: 22 passed in 3.18s. SQLite integrity ok; foreign key violations 0; closing balance 400/400 matched; 400/400 partial historical coverage. Database included 401 employees, including one additional employee. No database is bundled in this patch.

Limits: Streamlit unavailable in the validation environment; browser UI not executed. Full BD/CR and final specification not available for verification. The new module validates integrity and historical closing balance, not statutory leave accuracy. Existing engines remain separate simulations; automated posting, legal exception handling, end-to-end accrual/ledger/settlement integration and production security remain open.
