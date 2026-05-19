# v1.4.0 Test Quote Hotfix

## Purpose

Fix a Python syntax error in `tests/test_v1_4_dashboard_common_import_hotfix.py` caused by an unescaped nested double quote in the assertion checking `width="stretch"`.

## Files

- `tests/test_v1_4_dashboard_common_import_hotfix.py`
- `docs/v1_4_test_quote_hotfix_runbook.md`

## Acceptance

- `pytest -q` collects tests without `SyntaxError`.
- `dashboard/pages/09_Final_Recruiter_Package.py` imports `dashboard.common`.
- The generated v1.4 dashboard page uses `width="stretch"` and does not use `use_container_width`.
- `python -m src.reporting.run_final_recruiter_packaging --config configs/final_recruiter_packaging.yaml` still generates a compliant page.
- `bash scripts/v1_4_release_check.sh` passes.
