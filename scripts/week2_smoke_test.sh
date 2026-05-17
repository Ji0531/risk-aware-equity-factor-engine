#!/usr/bin/env bash
set -euo pipefail

python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
python -m src.data.universe_builder --db data/processed/research.duckdb --schema sql/schema.sql
pytest -q

echo "If .env has Tiingo/FRED keys, run:"
echo "python -m src.data.run_data_pipeline --vendor tiingo --start 2018-01-01 --limit 5 --sleep-seconds 0.5"
