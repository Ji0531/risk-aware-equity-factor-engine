#!/usr/bin/env bash
set -euo pipefail

echo "[1/7] Clean Python bytecode caches"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[2/7] pytest"
pytest -q

echo "[3/7] generate v1.3 WRDS validation/dashboard report"
python -m src.reporting.run_wrds_validation_dashboard_update --config configs/wrds_validation_dashboard.yaml

echo "[4/7] required v1.3 artifacts"
test -f docs/v1_3_wrds_validation_dashboard_report.md
test -f docs/release_notes_v1_3_0.md
test -f docs/v1_3_release_acceptance_summary.csv
test -f docs/v1_3_release_checklist.md
test -f data/processed/wrds_validation_dashboard/wrds_validation_dashboard_summary.csv
test -f data/processed/wrds_validation_dashboard/wrds_dashboard_cards.csv

echo "[5/7] acceptance gates"
python - <<'PY'
import pandas as pd
acc = pd.read_csv("docs/v1_3_release_acceptance_summary.csv")
if not acc["passed"].astype(bool).all():
    print(acc)
    raise SystemExit("v1.3 release acceptance has failed gates")
print(f"v1.3 release acceptance passed: {int(acc['passed'].sum())}/{len(acc)}")
PY

echo "[6/7] language/data gates"
grep -qi "not a live-trading claim" docs/release_notes_v1_3_0.md
grep -qi "raw WRDS rows are not included" docs/release_notes_v1_3_0.md
grep -qi "licensed WRDS" docs/v1_3_wrds_validation_dashboard_report.md
if grep -R --include='*.py' --exclude-dir='__pycache__' -n "use_container_width" dashboard; then
  echo "Deprecated Streamlit use_container_width found."
  exit 1
fi

echo "[7/7] data/secrets reminder"
echo "Do not commit .env, .pgpass, data/raw, data/interim, or data/processed."
echo "v1.3 release check complete."
