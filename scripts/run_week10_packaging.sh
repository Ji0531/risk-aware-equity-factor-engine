#!/usr/bin/env bash
set -euo pipefail

python -m src.reporting.run_packaging \
  --project-root . \
  --output-dir docs \
  --include-pdf

pytest -q
