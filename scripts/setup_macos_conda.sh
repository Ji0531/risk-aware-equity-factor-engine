#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="risk-factor"
PYTHON_VERSION="3.12"

conda create -n "$ENV_NAME" "python=$PYTHON_VERSION" -y
conda activate "$ENV_NAME"
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
pytest -q
