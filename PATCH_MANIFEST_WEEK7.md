# Week 7 Patch Manifest — Risk and Attribution

This patch adds the Week 7 risk-reporting layer required by the enhanced blueprint.

## Added / modified files

```text
configs/risk.yaml
src/risk/drawdown.py
src/risk/var_es.py
src/risk/attribution.py
src/risk/risk_contribution.py
src/risk/stress.py
src/risk/risk_pipeline.py
src/risk/run_risk_report.py
tests/test_week7_risk_attribution.py
docs/week7_risk_attribution_runbook.md
notebooks/06_risk_attribution.ipynb
PATCH_MANIFEST_WEEK7.md
DECISIONS.md
TASK_LOG.md
```

## Outputs created by the CLI

```text
data/processed/risk/risk_input_returns_long.csv
data/processed/risk/risk_performance_summary.csv
data/processed/risk/tail_risk_summary.csv
data/processed/risk/var_es_timeline.csv
data/processed/risk/var_exception_summary.csv
data/processed/risk/drawdown_timeseries.csv
data/processed/risk/factor_attribution_full_sample.csv
data/processed/risk/rolling_factor_attribution.csv
data/processed/risk/sector_exposures.csv
data/processed/risk/concentration_by_rebalance.csv
data/processed/risk/concentration_summary.csv
data/processed/risk/security_risk_contribution_latest.csv
data/processed/risk/sector_risk_contribution_latest.csv
data/processed/risk/stress_scenario_losses.csv
data/processed/risk/risk_acceptance_summary.csv
```

## Acceptance gate

Week 7 passes only if every strategy/cost-tier combination has drawdown, VaR/ES, factor attribution, sector exposure, and stress-loss outputs.  Risk reporting completeness is stored in `risk_acceptance_summary.csv`.
