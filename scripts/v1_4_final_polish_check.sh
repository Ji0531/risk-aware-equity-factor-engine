#!/usr/bin/env bash
set -euo pipefail

echo "[1/4] clean bytecode"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[2/4] pytest"
pytest -q

echo "[3/4] final polish docs"
for f in \
  README.md \
  docs/final_recruiter_package.md \
  docs/resume_final_bullets.md \
  docs/interview_final_script.md \
  docs/project_evidence_index.md \
  docs/recruiter_quickstart.md \
  docs/release_notes_v1_4_1_draft.md; do
  test -s "$f"
done

echo "[4/4] limitation language"
grep -qi "not a live-trading" README.md
grep -qi "not a market-beating" README.md
grep -qi "Raw WRDS rows are not included" docs/release_notes_v1_4_1_draft.md
grep -Eqi "PBO|overfitting" docs/interview_final_script.md

echo "v1.4 final polish check complete."
