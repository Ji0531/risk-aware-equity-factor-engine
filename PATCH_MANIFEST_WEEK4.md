# Week 4 Patch Manifest — Baseline Portfolios

## Added or modified files

```text
configs/backtest.yaml
src/portfolio/weights.py
src/portfolio/baseline.py
src/backtest/metrics.py
src/backtest/engine.py
src/backtest/run_baseline_backtest.py
tests/test_week4_baseline_portfolios.py
tests/test_week4_backtest_engine.py
docs/week4_baseline_portfolios_runbook.md
notebooks/04_portfolio_baseline.ipynb
PATCH_MANIFEST_WEEK4.md
DECISIONS.md
TASK_LOG.md
```

## Scope

- Equal-weight benchmark.
- Rank-weight long-only composite portfolio.
- Rank-weight long-only momentum diagnostic portfolio.
- Rank-weight long-only low-vol diagnostic portfolio.
- Daily mark-to-market.
- Gross and linear-net performance output.
- Portfolio weights, trades, risk snapshots, and constraint diagnostics.

## Not in scope yet

- Full spread model.
- Square-root impact model.
- Capacity curve.
- Constrained MVO.
- CVaR optimizer.
- Regime overlay.
