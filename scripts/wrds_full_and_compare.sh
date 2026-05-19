#!/usr/bin/env bash
set -euo pipefail

: "${WRDS_USERNAME:?Set WRDS_USERNAME first, e.g. export WRDS_USERNAME=paul03210}"

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --chunk-size-permnos 500 \
  --progress

python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds_full

python -m src.reporting.run_wrds_public_comparison \
  --config configs/wrds_comparison.yaml
