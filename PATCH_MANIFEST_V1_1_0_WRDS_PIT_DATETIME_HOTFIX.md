# v1.1.0 WRDS PIT datetime audit hotfix

Fixes a pandas runtime issue in `wrds_pit_audit()` where `pd.to_datetime(...).unique()` returns a `DatetimeArray` that does not implement `sort_values`.

## Files

- `src/data/wrds_institutional.py`
- `tests/test_v1_1_wrds_institutional.py`
- `docs/v1_1_wrds_pit_datetime_hotfix_runbook.md`

## Acceptance

- `pytest -q` passes.
- 25-PERMNO WRDS smoke test reaches and completes PIT audit.
- `pit_audit_log` has `run_id = 'v1.1_wrds'` rows.
- No licensed WRDS rows are printed or shared.
