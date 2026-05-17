# Week 5 Costs and Capacity Runbook

## Purpose

Week 5 turns the Week 4 baseline portfolios into implementability evidence. The goal is not to make the backtest look better. The goal is to show whether a strategy survives basic trading frictions and whether capacity assumptions are plausible.

The pipeline reads Week 4 artifacts from `data/processed/backtests` and writes cost/capacity artifacts to `data/processed/costs_capacity`.

## Inputs

Required Week 4 files:

```text
data/processed/backtests/baseline_daily_returns.csv
data/processed/backtests/baseline_trades.csv
data/processed/backtests/baseline_metrics.csv
data/processed/backtests/baseline_constraint_diagnostics.csv
```

Required DuckDB table:

```text
prices_daily
```

## Outputs

```text
data/processed/costs_capacity/baseline_daily_returns_costed.csv
data/processed/costs_capacity/baseline_metrics_cost_tiers.csv
data/processed/costs_capacity/baseline_cumulative_wealth_cost_tiers.csv
data/processed/costs_capacity/trade_cost_estimates.csv
data/processed/costs_capacity/rebalance_cost_summary.csv
data/processed/costs_capacity/cost_drag_by_source.csv
data/processed/costs_capacity/turnover_decomposition.csv
data/processed/costs_capacity/adv_usage.csv
data/processed/costs_capacity/capacity_curve.csv
data/processed/costs_capacity/capacity_summary.csv
```

If persistence is enabled, `executions` receives `week5_*` rows with estimated linear, spread, impact, and participation-rate fields. Week 4 rows are not overwritten.

## Cost tiers

The reported return tiers are:

1. `gross`
2. `linear_net`
3. `spread_net`
4. `impact_net`
5. `capacity_adjusted`

The public MVP does not have quoted bid/ask spread data. Therefore spread cost is a liquidity-tier proxy from rolling dollar ADV. Impact cost uses a square-root proxy from rolling ADV and realized volatility.

## Command

```bash
python -m src.execution.run_cost_capacity \
  --db data/processed/research.duckdb \
  --backtest-dir data/processed/backtests \
  --execution-config configs/execution.yaml \
  --output-dir data/processed/costs_capacity
```

## Acceptance checklist

- `pytest -q` passes.
- `baseline_metrics_cost_tiers.csv` has all five cost tiers for each strategy.
- `trade_cost_estimates.csv` has non-negative costs.
- `adv_usage.csv` shows participation-rate diagnostics.
- `capacity_curve.csv` has one curve per strategy.
- `capacity_summary.csv` exists.
- Any ADV cap breach is visible, not silent.
- If impact/capacity destroys a strategy, the result is documented as a failure case.

## Interpretation rules

- Do not compare only gross Sharpe.
- Do not call a strategy implementable until spread-net, impact-net, and capacity-adjusted results are reviewed.
- If equal-weight remains strongest after costs, that is useful evidence: the factor tilt may be weak in the public current-constituent universe.
- Keep the public-only limitation visible until WRDS CRSP/Compustat/CCM replication is implemented.
