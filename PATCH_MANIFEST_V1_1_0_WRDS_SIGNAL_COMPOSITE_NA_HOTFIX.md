# v1.1.0 WRDS Signal Composite NA Hotfix

## Purpose

Fixes a WRDS value/quality activation runtime error in which `weighted_composite()` attempted to cast pandas `pd.NA` object values directly to `float64`, producing:

```text
TypeError: float() argument must be a string or a real number, not 'NAType'
```

## Files changed

```text
src/signals/composite.py
tests/test_v1_1_weighted_composite_na_compat.py
docs/v1_1_wrds_signal_composite_na_hotfix_runbook.md
```

## Key change

`weighted_composite()` now normalizes component columns with `pd.to_numeric(errors="coerce")`, converting pandas nullable missing values to numeric NaN before row-wise weighted averaging.
