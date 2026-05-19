# v1.1.0 WRDS Signal Activation Hotfix

## Purpose

Fix `value_quality_coverage()` so it can be called on partial value/quality frames before `composite_score` has been constructed.

## Files changed

- `src/signals/wrds_value_quality_pipeline.py`
- `tests/test_v1_1_wrds_signal_activation.py`
- `docs/v1_1_wrds_signal_activation_hotfix_runbook.md`

## Acceptance gate

- `pytest -q` passes.
- `run_wrds_value_quality_signals` succeeds.
- Coverage output reports `n_composite=0` for partial frames rather than raising `KeyError`.
