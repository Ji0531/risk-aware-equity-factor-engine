#!/usr/bin/env bash
set -euo pipefail

echo "[1/7] Python"
python --version
which python

echo "[2/7] Tests"
pytest -q

echo "[3/7] Packaging"
python -m src.reporting.run_packaging --project-root . --output-dir docs --include-pdf

echo "[4/7] Required docs"
test -f docs/final_report.md
test -f docs/final_report.html
test -f docs/final_report.pdf
test -f docs/model_validation_memo.md
test -f docs/recruiter_readme.md
test -f docs/resume_bullets.md
test -f docs/interview_pitch.md
test -f docs/reproducibility_checklist.md
test -f docs/packaging_acceptance_summary.csv

echo "[5/7] PBO warning retained"
grep -R "PBO\|pbo_proxy" docs/final_report.md docs/model_validation_memo.md docs/packaging_acceptance_summary.csv >/dev/null

echo "[6/7] Streamlit deprecated width parameter check"
if grep -R "use_container_width" dashboard; then
  echo "Deprecated Streamlit use_container_width found. Replace with width=\"stretch\" or width=\"content\"." >&2
  exit 1
fi

echo "[7/7] Git status"
git status --short

echo "Release check complete. Run: streamlit run dashboard/app.py"
