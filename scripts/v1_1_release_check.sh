#!/usr/bin/env bash
set -euo pipefail

export PYTHONDONTWRITEBYTECODE=1
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[1/5] pytest"
pytest -q

echo "[2/5] public-vs-WRDS comparison artifacts"
test -f data/processed/wrds_comparison/public_vs_wrds_panel_summary.csv
test -f data/processed/wrds_comparison/public_vs_wrds_ic_comparison.csv
test -f data/processed/wrds_comparison/public_vs_wrds_acceptance_summary.csv

echo "[3/5] generate v1.1 report"
python -m src.reporting.run_institutional_report_update --config configs/wrds_report.yaml

echo "[4/5] report language gates"
grep -qi "not a live-trading claim" docs/v1_1_institutional_report.md
grep -qi "licensed WRDS" docs/v1_1_institutional_report.md
grep -qi "limitations" docs/release_notes_v1_1_0.md

echo "[5/5] data/secrets status reminder"
git status --short
printf '\nDo not commit .env, .pgpass, data/raw, data/interim, or data/processed.\n'
