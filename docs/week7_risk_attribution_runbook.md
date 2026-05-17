# Week 7 Risk and Attribution Runbook

## Objective

Week 7 adds portfolio risk reporting for the baseline and optimized strategies that already passed Week 4–6 gates.  The goal is not to improve returns; the goal is to answer whether the strategies have visible and explainable drawdown, tail-risk, factor, sector, concentration, and stress-loss diagnostics.

## Inputs

```text
data/processed/backtests/baseline_daily_returns.csv
data/processed/costs_capacity/baseline_daily_returns_costed.csv
data/processed/optimized/optimized_daily_returns.csv
data/processed/research.duckdb
configs/risk.yaml
```

The Week 5 costed baseline file is preferred because it contains gross, linear-net, spread-net, impact-net, and capacity-adjusted return tiers. Week 6 optimized portfolios currently have gross and linear-net tiers.

## Command

```bash
python -m src.risk.run_risk_report \
  --db data/processed/research.duckdb \
  --risk-config configs/risk.yaml \
  --backtest-dir data/processed/backtests \
  --cost-dir data/processed/costs_capacity \
  --optimized-dir data/processed/optimized \
  --output-dir data/processed/risk
```

## Outputs

```text
risk_performance_summary.csv
 tail_risk_summary.csv
 var_es_timeline.csv
 var_exception_summary.csv
 drawdown_timeseries.csv
 factor_attribution_full_sample.csv
 rolling_factor_attribution.csv
 sector_exposures.csv
 concentration_summary.csv
 security_risk_contribution_latest.csv
 sector_risk_contribution_latest.csv
 stress_scenario_losses.csv
 risk_acceptance_summary.csv
```

## Acceptance gate

`risk_acceptance_summary.csv` must have `passed=True` for all strategy/cost-tier combinations.  If any row fails, the project is incomplete for portfolio/risk recruiting until the missing diagnostic is generated or explicitly documented.

## Interpretation rules

- VaR and ES are positive loss magnitudes.
- VaR exceptions are computed with a shifted rolling window so the current day does not set its own risk threshold.
- Factor attribution uses FF5 plus momentum from the existing `factor_benchmarks_daily` table.
- Sector exposure and risk contribution use the same portfolio weights that produced the backtest. Week 5 costed baseline rows reuse Week 4 weights because the portfolio is identical; only the cost tiers differ.
- Stress scenarios are diagnostics, not forecasts.
- Do not claim live deployability from this module. Use it to document risk profile and failure modes.
