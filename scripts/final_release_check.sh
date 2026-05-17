#!/usr/bin/env bash
set -euo pipefail

# Stale bytecode can make Streamlit execute old dashboard code and can also
# cause grep-based static checks to report binary false positives. Clean it
# before validating the release tree.
echo "[0/8] Clean Python bytecode caches"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

# Prevent new bytecode during the release check itself.
export PYTHONDONTWRITEBYTECODE=1

echo "[1/8] Python"
python --version
which python

echo "[2/8] Tests"
pytest -q

echo "[3/8] Packaging"
python -m src.reporting.run_packaging --project-root . --output-dir docs --include-pdf

echo "[4/8] Required docs"
test -f docs/final_report.md
test -f docs/final_report.html
test -f docs/final_report.pdf
test -f docs/model_validation_memo.md
test -f docs/recruiter_readme.md
test -f docs/resume_bullets.md
test -f docs/interview_pitch.md
test -f docs/reproducibility_checklist.md
test -f docs/packaging_acceptance_summary.csv

echo "[5/8] PBO warning retained"
grep -R "PBO\|pbo_proxy" docs/final_report.md docs/model_validation_memo.md docs/packaging_acceptance_summary.csv >/dev/null

echo "[6/8] Streamlit deprecated width parameter source check"
if grep -R --include='*.py' --exclude-dir='__pycache__' "use_container_width" dashboard; then
  echo "Deprecated Streamlit use_container_width found in dashboard source. Replace with width=\"stretch\" or width=\"content\"." >&2
  exit 1
fi

echo "[7/8] Runtime bytecode cache check"
if find dashboard -type d -name "__pycache__" | grep -q .; then
  echo "dashboard __pycache__ directories should not remain after release check." >&2
  exit 1
fi

echo "[8/8] Git status"
git status --short

echo "Release check complete. Run: streamlit run dashboard/app.py"
