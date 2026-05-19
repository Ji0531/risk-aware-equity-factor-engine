#!/usr/bin/env bash
set -euo pipefail

: "${WRDS_USERNAME:=}"
if [[ -z "${WRDS_USERNAME}" ]]; then
  read -r -p "WRDS username: " WRDS_USERNAME
fi
export WRDS_USERNAME

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --create-pgpass
