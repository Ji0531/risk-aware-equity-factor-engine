#!/usr/bin/env bash
set -euo pipefail

: "${WRDS_USERNAME:?Set WRDS_USERNAME first, for example: export WRDS_USERNAME=paul03210}"

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --connection-test
