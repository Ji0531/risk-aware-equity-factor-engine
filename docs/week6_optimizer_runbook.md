# Week 6 Runbook — Constrained Optimizer

## Purpose

Week 6 adds a constrained long-only mean-variance optimizer. The goal is not to
claim that optimization improves returns. The goal is to prove that the research
engine can solve a realistic portfolio construction problem with logged solver
status, constraints, turnover control, covariance shrinkage, and a fallback path.

## Inputs

- `data/processed/research.duckdb`
- `prices_daily`
- `factor_signals_monthly`
- `security_master`
- `configs/optimizer.yaml`

## Command

```bash
python -m src.backtest.run_optimized_backtest \
  --db data/processed/research.duckdb \
  --optimizer-config configs/optimizer.yaml \
  --output-dir data/processed/optimized
```

## Outputs

```text
data/processed/optimized/
  optimized_daily_returns.csv
  optimized_cumulative_wealth.csv
  optimized_metrics.csv
  optimized_portfolio_weights.csv
  optimized_trades.csv
  optimized_risk_snapshots.csv
  optimizer_diagnostics.csv
  optimizer_acceptance_summary.csv
```

## Acceptance gate

- `pytest -q` passes.
- `optimizer_acceptance_summary.csv` exists.
- `solver_success_rate >= 0.95` for every optimized strategy, or failures are
  explicitly documented.
- `max_weight_breach <= 1e-6`.
- Optimized run IDs are persisted to `portfolio_weights`, `executions`, and
  `risk_snapshot` with prefix `week6_%`.

## Interpretation control

Week 6 output is optimizer feasibility evidence. Optimized strategies are not final
investment evidence until spread-net, impact-net, capacity-adjusted, risk attribution,
VaR/ES, stress tests, and validation are applied.


Additional Week 6 control: optimizer diagnostics now include ADV participation rate and breach count where rolling dollar-volume data is available.
