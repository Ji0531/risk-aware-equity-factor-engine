# Week 9 Validation and Robustness Runbook

Week 9 validates the research process rather than tuning the strategy. The goal
is to determine whether the public-MVP evidence is stable across subperiods,
transaction-cost assumptions, optimizer feasibility, risk reporting, and the
conservative regime overlay.

## Run

```bash
python -m src.backtest.run_validation_report \
  --db data/processed/research.duckdb \
  --validation-config configs/validation.yaml \
  --cost-dir data/processed/costs_capacity \
  --optimized-dir data/processed/optimized \
  --risk-dir data/processed/risk \
  --regime-dir data/processed/regime \
  --signal-dir data/processed/signals \
  --output-dir data/processed/validation
```

## Outputs

- `validation_input_returns_long.csv`
- `validation_subperiod_performance.csv`
- `validation_transaction_cost_sensitivity.csv`
- `validation_purged_cv_summary.csv`
- `validation_bootstrap_summary.csv`
- `validation_pbo_proxy.csv`
- `validation_acceptance_summary.csv`
- `validation_failure_cases.md`

## Acceptance rule

The validation gate passes if at least two robustness dimensions pass and the
failure memo is present. A pass does not mean deployable strategy; it means the
engine has produced validation evidence with limitations disclosed.

## Required interpretation

- Do not tune parameters after reading the validation table.
- If PBO proxy or subperiod stability is weak, downgrade the conclusion to
  `research_observation_only`.
- Keep the public-only current large-cap universe limitation visible until the
  WRDS CRSP/Compustat/CCM route is implemented.
