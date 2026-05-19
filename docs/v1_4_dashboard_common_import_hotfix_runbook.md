# v1.4 Dashboard Common Import Hotfix

This hotfix fixes the `test_week10_dashboard_import_path.py` failure introduced by the v1.4 Final Recruiter Package page.

Root cause: `dashboard/pages/09_Final_Recruiter_Package.py` bootstrapped `sys.path` but did not import `dashboard.common`, while the dashboard import-path regression test requires every dashboard entrypoint/page to use the shared `dashboard.common` module after project-root bootstrapping.

The hotfix updates both the generated page and the `write_dashboard_page()` generator in `src/reporting/final_recruiter_packaging.py` so re-running `python -m src.reporting.run_final_recruiter_packaging` will not reintroduce the issue.
