#!/usr/bin/env bash
set -euo pipefail

echo "[1/7] clean bytecode"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[2/7] pytest"
pytest -q

echo "[3/7] generate v1.4 final recruiter packaging"
python -m src.reporting.run_final_recruiter_packaging --config configs/final_recruiter_packaging.yaml

echo "[4/7] required artifacts"
for f in \
  docs/final_recruiter_package.md \
  docs/resume_final_bullets.md \
  docs/interview_final_script.md \
  docs/project_evidence_index.md \
  docs/release_notes_v1_4_0.md \
  docs/v1_4_release_acceptance_summary.csv \
  docs/v1_4_release_checklist.md \
  dashboard/pages/09_Final_Recruiter_Package.py; do
  test -f "$f" || { echo "missing $f"; exit 1; }
done

echo "[5/7] acceptance gates"
python - <<'PY'
import pandas as pd
acc = pd.read_csv('docs/v1_4_release_acceptance_summary.csv')
if not acc['passed'].astype(str).str.lower().eq('true').all():
    print(acc)
    raise SystemExit('v1.4 release acceptance has failed gates')
print(f"v1.4 release acceptance passed: {acc['passed'].sum()}/{len(acc)}")
PY

echo "[6/7] language/data gates"
grep -qi "not a live-trading claim" docs/release_notes_v1_4_0.md
grep -qi "Raw WRDS rows are not included" docs/release_notes_v1_4_0.md
grep -qi "PBO" docs/final_recruiter_package.md

echo "[7/7] data/secrets reminder"
echo "Do not commit .env, .pgpass, data/raw, data/interim, or data/processed."
echo "v1.4 release check complete."
