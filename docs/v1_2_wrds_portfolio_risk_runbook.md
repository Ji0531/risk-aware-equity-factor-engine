# v1.2.0 WRDS Portfolio / Risk Extension Runbook

## Purpose

v1.2.0 extends the v1.1 WRDS institutional signal panel into portfolio and risk diagnostics. It does **not** claim a deployable strategy. It asks whether WRDS value/quality/momentum/low-vol signals can be passed through a long-only portfolio, cost tiers, and risk metrics without violating PIT discipline.

## Required upstream artifacts

- `data/processed/research.duckdb`
- `factor_signals_monthly` with `CRSP:%` rows
- `prices_daily` with `CRSP:%` rows
- `pit_audit_log` with `v1.1_wrds` or `fundamentals_pti` audit rows
- optional public route risk outputs under `data/processed/risk`

## Commands

```bash
python -m src.backtest.run_wrds_portfolio_backtest \
  --config configs/wrds_portfolio.yaml
```

## Outputs

```text
data/processed/wrds_portfolio_risk/
  wrds_portfolio_weights.csv
  wrds_portfolio_weight_diagnostics.csv
  wrds_portfolio_daily_returns.csv
  wrds_portfolio_trades.csv
  wrds_portfolio_metrics.csv
  wrds_portfolio_risk_summary.csv
  wrds_portfolio_cumulative_wealth.csv
  public_vs_wrds_portfolio_comparison.csv
  wrds_portfolio_acceptance_summary.csv
  wrds_portfolio_report.md
```

## Acceptance gates

- WRDS signal rows exist.
- Required cost tiers exist.
- Portfolio metric rows are generated.
- Weights are fully invested and max-weight compliant.
- WRDS PIT audit has zero failed rows.
- Report explicitly states this is not a live-trading claim.

## Data policy

Do not commit or publish `data/raw`, `data/interim`, `data/processed`, `.env`, or `.pgpass`. Licensed WRDS rows must remain local. Only aggregate portfolio/risk diagnostics may be shared.
