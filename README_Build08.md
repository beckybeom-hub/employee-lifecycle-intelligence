# Build 08 — Bilingual Interface

Patch for the Build 07 public demo repository. English is the default, and the sidebar Language / 언어 switch selects Korean for the current session. Navigation and form choices retain their original values; translation is presentation-only. Seed data, session database isolation, calculation rules, and the existing repository URL are unchanged.

Replace app.py and the four *_ui.py files, add i18n.py and tests/test_i18n.py. Keep all other existing files. Commit to the existing main branch. No new dependencies.

Local test: `python -m pytest -q` (28 passed in the development environment). `python -m streamlit run app.py` to check the actual browser UI.

Limitations: Streamlit is not installed in the verification environment, so browser rendering, language switching, widget state retention, and cloud deployment have not been tested. Some free-text values, original employee data, codes, framework/system messages and unmapped dynamic text remain in English. Widget input state may reset on switching language depending on Streamlit version. No change to existing prototype/legal readiness limitations.
