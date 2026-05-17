# Week 9 Hotfix: Validation Config Field Name

## Issue
`run_validation_report` failed in `build_acceptance_summary` with:

```text
AttributeError: 'ValidationConfig' object has no attribute 'max_allowed_average_sharpe_decay'.
Did you mean: 'max_allowed_average_sharpe_decay_from_costs'?
```

## Root cause
The dataclass field and YAML loader used `max_allowed_average_sharpe_decay_from_costs`,
but `build_acceptance_summary` referenced the obsolete shorter name.

## Fix
- Updated `src/backtest/validation.py` to use `config.max_allowed_average_sharpe_decay_from_costs`.
- Added regression tests so this mismatch fails under `pytest` before runtime.

## Files
- `src/backtest/validation.py`
- `tests/test_week9_validation_config_regression.py`
