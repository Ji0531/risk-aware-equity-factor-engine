#!/usr/bin/env bash
set -euo pipefail

python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
pytest -q
