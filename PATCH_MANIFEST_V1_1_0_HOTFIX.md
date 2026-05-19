# v1.1.0 WRDS Hotfix: Fundamental Signal Preprocess Compatibility

## Problem
`src/signals/fundamental_signals.py` imported `cross_sectional_zscore` and
`winsorize_series`, but the Week 3 preprocessing module exposed only panel-level
`zscore_by_date` and `winsorize_by_date` helpers. This caused pytest collection
to fail before the WRDS institutional tests could run.

## Fix
- Add `winsorize_series(series, lower, upper)` to `src/signals/preprocess.py`.
- Add `cross_sectional_zscore(series)` to `src/signals/preprocess.py`.
- Add a regression test that imports the WRDS fundamental signal layer and
  generates value/quality z-scores.

## Acceptance
- `pytest -q` passes.
- `python -m src.data.run_wrds_institutional_pipeline --dry-run ...` can run.
- No licensed WRDS rows are printed or committed.
