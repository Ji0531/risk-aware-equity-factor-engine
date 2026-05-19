#!/usr/bin/env bash
set -euo pipefail

echo "[1/5] pytest"
pytest -q

echo "[2/5] generate v1.2 report"
python -m src.reporting.run_wrds_portfolio_report_update --config configs/wrds_portfolio_release.yaml

echo "[3/5] required v1.2 docs"
test -f docs/v1_2_wrds_portfolio_risk_report.md
test -f docs/v1_2_model_validation_addendum.md
test -f docs/release_notes_v1_2_0.md
test -f docs/v1_2_release_acceptance_summary.csv
test -f docs/v1_2_release_checklist.md

echo "[4/5] language gates"
grep -qi "not a live-trading claim" docs/v1_2_wrds_portfolio_risk_report.md
grep -qi "not a market-beating claim" docs/release_notes_v1_2_0.md
grep -qi "licensed WRDS raw rows" docs/release_notes_v1_2_0.md

echo "[5/5] data/secrets status reminder"
echo "Do not commit .env, .pgpass, data/raw, data/interim, or data/processed."

echo "v1.2 release check complete."
