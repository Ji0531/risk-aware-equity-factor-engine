# v1.1.0 WRDS Signal Composite NA Hotfix Runbook

## Error fixed

```text
TypeError: float() argument must be a string or a real number, not 'NAType'
```

This happened during WRDS value/quality activation when the WRDS-specific signal config enabled value and quality, but the price-only monthly preprocessing stage still had `pd.NA` placeholders for those components.

## Fix

`src/signals/composite.py` now converts signal component columns with `pd.to_numeric(errors="coerce")` before row-wise weighted averaging.

## Commands

```bash
pytest -q
python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds
```

## Acceptance gate

```text
pytest passes
No TypeError from NAType during weighted_composite
WRDS signal activation runs
value_coverage > 0
quality_coverage > 0
signal_ic_summary.csv contains value_z and quality_z rows
```
