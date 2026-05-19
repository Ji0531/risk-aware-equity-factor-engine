# v1.1.0 WRDS PIT datetime audit hotfix

## Problem

The WRDS smoke test completed raw extraction, normalization, and DuckDB upserts, then failed in `wrds_pit_audit()`:

```text
AttributeError: 'DatetimeArray' object has no attribute 'sort_values'
```

The failure occurred because `pd.to_datetime(pd.Series(...).unique())` can produce a pandas `DatetimeArray`. A `Series` has `sort_values`; a `DatetimeArray` does not.

## Fix

Normalize rebalance dates through a pandas `Series`, then call `drop_duplicates()` and `sort_values()` on the Series before iterating.

## Commands

```bash
pytest -q

export WRDS_USERNAME=paul03210
python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --limit-permnos 25
```

## Gate

The smoke test passes only when raw extraction, normalization, DuckDB upserts, and WRDS PIT audit logging all complete.
