# Week 8 Hotfix: datetime64 unit normalization for regime overlay

## Problem

The Week 8 regime overlay failed inside `pd.merge_asof` with:

```text
pandas.errors.MergeError: incompatible merge keys [0] dtype('<M8[ns]') and dtype('<M8[us]'), must be the same type
```

This can happen because DuckDB/Arrow-derived date columns can arrive as `datetime64[us]`, while CSV/pandas-derived date columns often arrive as `datetime64[ns]`. Pandas requires exact dtype compatibility for `merge_asof` keys.

## Fix

- Added `src/regime/time_utils.py` with `to_datetime64ns()` and `normalize_datetime64ns_column()`.
- Normalized all regime/as-of merge keys to timezone-naive `datetime64[ns]` before joins.
- Applied normalization in:
  - `src/regime/rule_based.py`
  - `src/regime/exposure_policy.py`
- Added regression tests in `tests/test_week8_datetime_dtype_regression.py`.

## Acceptance gate

```bash
pytest -q
python -m src.regime.run_regime_overlay \
  --db data/processed/research.duckdb \
  --regime-config configs/regime.yaml \
  --cost-dir data/processed/costs_capacity \
  --optimized-dir data/processed/optimized \
  --output-dir data/processed/regime
```

The Week 8 command should no longer fail on datetime64[ns] vs datetime64[us] merge keys.
