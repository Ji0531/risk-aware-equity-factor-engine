# Week 4 Baseline Portfolios Runbook

## Objective

Week 4 converts the Week 3 signal table into reproducible baseline portfolios. This is intentionally not the optimizer stage. The goal is to create a clean PnL, weights, trades, and exposure trail before adding spread costs, impact costs, capacity, MVO, CVaR, or regime overlays.

## Strategies

The default baseline ladder is:

1. `equal_weight`: fully invested long-only benchmark over the eligible universe.
2. `rank_composite_long_only`: long-only rank tilt using the pre-registered composite score.
3. `rank_momentum_long_only`: single-signal diagnostic using momentum.
4. `rank_lowvol_long_only`: single-signal diagnostic using low-volatility.

The liquidity signal is not treated as standalone alpha. It remains an eligibility/cost-awareness input and will become more important in Week 5.

## Timing rule

Signals are observed on `signal_date`. Portfolio weights are applied only to daily returns with `trade_date > signal_date` and `trade_date <= next_signal_date`. This prevents same-day close-to-close look-ahead.

## Command

```bash
python -m src.backtest.run_baseline_backtest \
  --db data/processed/research.duckdb \
  --backtest-config configs/backtest.yaml \
  --optimizer-config configs/optimizer.yaml \
  --output-dir data/processed/backtests
```

## Outputs

```text
data/processed/backtests/
  baseline_daily_returns.csv
  baseline_cumulative_wealth.csv
  baseline_metrics.csv
  baseline_portfolio_weights.csv
  baseline_trades.csv
  baseline_risk_snapshots.csv
  baseline_constraint_diagnostics.csv
```

The engine also writes Week 4 records to:

```text
portfolio_weights
executions
risk_snapshot
```

## Acceptance gate

Week 4 passes when:

- `pytest -q` passes.
- `baseline_daily_returns.csv` exists and has nonzero rows.
- `baseline_metrics.csv` includes both `gross` and `linear_net` rows.
- `baseline_portfolio_weights.csv` has weights that sum to 1 by rebalance date and strategy.
- `baseline_constraint_diagnostics.csv` has no material max-weight or fully-invested breaches.
- `portfolio_weights`, `executions`, and `risk_snapshot` are populated for Week 4 run IDs.

## Known limitations

- Spread, impact, ADV participation, and capacity are placeholders until Week 5.
- This is still a public-current-constituent universe, so survivorship limitations remain.
- Negative signal results must be preserved as diagnostics, not hidden.
