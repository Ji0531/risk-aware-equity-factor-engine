# Week 9 Validation and Robustness Patch

## Added or modified

- `configs/validation.yaml`
- `src/backtest/validation.py`
- `src/backtest/run_validation_report.py`
- `tests/test_week9_validation.py`
- `docs/week9_validation_runbook.md`
- `notebooks/08_validation_failure_cases.ipynb`
- `PATCH_MANIFEST_WEEK9.md`

## Purpose

Week 9 converts prior outputs into a validation appendix: subperiod stability,
transaction-cost sensitivity, purged/embargoed CV diagnostics, block-bootstrap
confidence intervals, a CSCV/PBO-style proxy, and a failure-case memo.
