# v1.4.0 Dashboard Common Import Hotfix

Files modified:

- `src/reporting/final_recruiter_packaging.py`
- `dashboard/pages/09_Final_Recruiter_Package.py`
- `tests/test_v1_4_dashboard_common_import_hotfix.py`
- `docs/v1_4_dashboard_common_import_hotfix_runbook.md`

Purpose:

- Ensure the new v1.4 dashboard page imports `dashboard.common` after project-root `sys.path` bootstrap.
- Ensure the v1.4 packaging generator writes a test-compatible page.
- Preserve raw WRDS data non-distribution; the dashboard reads only generated aggregate docs/CSV artifacts.
