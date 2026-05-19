# v1.1.0 WRDS Signal Activation Hotfix Runbook

This hotfix resolves a `KeyError: composite_score` raised by `value_quality_coverage()` when called on a partial frame produced by `add_value_quality_signals()`. The coverage helper now treats absent optional columns as zero coverage.

Run:

```bash
pytest -q
python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds
```

Do not print or commit licensed WRDS data rows. Share only count/coverage/IC summaries.
