#!/usr/bin/env bash
set -euo pipefail

python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds
