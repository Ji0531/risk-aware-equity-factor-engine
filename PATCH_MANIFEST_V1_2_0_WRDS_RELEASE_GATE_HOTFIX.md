# PATCH MANIFEST — v1.2.0 WRDS Release Gate Hotfix

Files:
- `src/reporting/wrds_portfolio_report.py`
- `scripts/v1_2_release_check.sh`
- `tests/test_v1_2_wrds_release_gate_hotfix.py`
- `docs/v1_2_wrds_release_gate_hotfix_runbook.md`

Fixes:
- Makes the `no_wrds_raw_rows_in_release` gate accept equivalent safe wording such as `Licensed WRDS rows are not printed, committed, or attached to the release`.
- Adds explicit `Raw WRDS rows are not included in the repository or release assets` language to v1.2 generated docs.
- Makes `scripts/v1_2_release_check.sh` fail if any release acceptance gate is false.
