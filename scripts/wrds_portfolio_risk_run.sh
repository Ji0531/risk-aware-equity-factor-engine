#!/usr/bin/env bash
set -euo pipefail

python -m src.backtest.run_wrds_portfolio_risk \
  --config configs/wrds_portfolio_risk.yaml

ls -lh data/processed/wrds_portfolio_risk
cat data/processed/wrds_portfolio_risk/wrds_portfolio_acceptance_summary.csv
