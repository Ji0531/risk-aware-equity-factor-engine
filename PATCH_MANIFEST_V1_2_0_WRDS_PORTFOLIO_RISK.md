# PATCH MANIFEST — v1.2.0 WRDS Portfolio / Risk Extension

This patch extends the v1.1.0 WRDS signal panel into a portfolio/risk stack.

Files added or modified:

```text
configs/wrds_portfolio.yaml
src/backtest/wrds_portfolio_engine.py
src/backtest/run_wrds_portfolio_backtest.py
tests/test_v1_2_wrds_portfolio_risk.py
docs/v1_2_wrds_portfolio_risk_runbook.md
scripts/wrds_portfolio_risk_smoke_test.sh
```

Scope:
- Long-only WRDS rank portfolios using `CRSP:%` rows from `factor_signals_monthly`.
- Gross, linear-net, spread-net, impact-net, and capacity-adjusted cost tiers.
- Daily mark-to-market using `prices_daily.ret_adj`.
- Portfolio metrics, VaR/ES, drawdown, turnover, and public-vs-WRDS portfolio comparison.
- Aggregate outputs only; no licensed WRDS rows are printed or exported.

