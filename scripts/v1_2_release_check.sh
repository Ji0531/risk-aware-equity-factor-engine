#!/usr/bin/env bash
set -euo pipefail

echo "[1/6] Clean Python bytecode caches"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[2/6] pytest"
pytest -q

echo "[3/6] generate v1.2 report"
python -m src.reporting.run_wrds_portfolio_report_update --config configs/wrds_portfolio_release.yaml

echo "[4/6] required v1.2 docs"
test -f docs/v1_2_wrds_portfolio_risk_report.md
test -f docs/v1_2_model_validation_addendum.md
test -f docs/release_notes_v1_2_0.md
test -f docs/v1_2_release_acceptance_summary.csv
test -f docs/v1_2_release_checklist.md

echo "[5/6] release acceptance gates"
python - <<'PY'
import pandas as pd
from pathlib import Path
p = Path('docs/v1_2_release_acceptance_summary.csv')
df = pd.read_csv(p)
if df.empty:
    raise SystemExit('v1.2 acceptance summary is empty')
failed = df.loc[~df['passed'].astype(str).str.lower().isin(['true', '1', 'yes'])]
if not failed.empty:
    print(failed.to_string(index=False))
    raise SystemExit('v1.2 release acceptance has failed gates')
print(f'v1.2 release acceptance passed: {len(df)}/{len(df)}')
PY

echo "[6/6] language and data/secrets gates"
grep -qi "not a live-trading claim" docs/v1_2_wrds_portfolio_risk_report.md
grep -qi "not a market-beating claim" docs/release_notes_v1_2_0.md
grep -qi "raw WRDS rows are not included" docs/release_notes_v1_2_0.md
grep -qi "licensed WRDS raw rows" docs/release_notes_v1_2_0.md

echo "Do not commit .env, .pgpass, data/raw, data/interim, or data/processed."
echo "v1.2 release check complete."
