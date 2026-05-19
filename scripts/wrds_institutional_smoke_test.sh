#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "${WRDS_USERNAME:-}" \
  --dry-run \
  --limit-permnos "${WRDS_LIMIT_PERMNOS:-25}"

pytest -q tests/test_v1_1_wrds_institutional.py
