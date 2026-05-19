#!/usr/bin/env bash
set -euo pipefail

echo "[1/5] clean bytecode"
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

echo "[2/5] pytest"
pytest -q

echo "[3/5] required final polish artifacts"
for f in \
  README.md \
  docs/final_recruiter_package.md \
  docs/resume_final_bullets.md \
  docs/interview_final_script.md \
  docs/project_evidence_index.md \
  docs/release_notes_v1_4_1.md; do
  test -f "$f" || { echo "Missing $f"; exit 1; }
done

echo "[4/5] language gates"
grep -qi "not a market-beating" README.md
grep -qi "not a live-trading" README.md
grep -qi "Raw WRDS rows" docs/release_notes_v1_4_1.md
grep -Eqi "PBO|overfitting" docs/release_notes_v1_4_1.md

echo "[5/5] data/secrets reminder"
echo "Do not commit .env, .pgpass, data/raw, data/interim, or data/processed."
echo "v1.4.1 final polish release check complete."
