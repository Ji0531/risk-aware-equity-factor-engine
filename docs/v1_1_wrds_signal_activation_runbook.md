# v1.1.0 WRDS Value/Quality Signal Activation Runbook

This runbook activates value and quality only after the WRDS institutional pipeline has passed PIT audit.

## Preconditions

- `pytest -q` passes.
- WRDS staged load has completed at 25, 100, and 500 PERMNO samples.
- `pit_audit_log` has `run_id = 'v1.1_wrds'` rows and no failed rows.
- `fundamentals_pti` has non-empty `CRSP:%` rows.
- Do not print or share licensed WRDS rows.

## Command

```bash
python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds
```

## Acceptance gate

- `value_coverage > 0` and `quality_coverage > 0`.
- `wrds_value_quality_coverage.csv` exists.
- `signal_ic_summary.csv` includes `value_z` and `quality_z` rows with `n_dates > 0`, or the sample-size limitation is documented.
- `factor_signals_monthly` contains `CRSP:%` rows with non-null `value_z` or `quality_z`.
- No licensed WRDS rows are printed or committed.

## Interpretation

Value/quality activation is not a claim that the strategy works. It is a PIT-controlled signal availability gate. If value or quality IC is weak, document it as weak evidence rather than tuning it away.
