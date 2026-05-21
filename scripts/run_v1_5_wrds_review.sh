#!/usr/bin/env bash
set -euo pipefail

# Run from project root after the WRDS production portfolio/risk pipeline has completed.
# This script uses aggregate derived diagnostics only; it does not print raw WRDS rows.

python -m src.reporting.run_wrds_project_audit \
  --project-root . \
  --db data/processed/research.duckdb \
  --portfolio-dir data/processed/wrds_portfolio_risk \
  --signal-dir data/processed/signals_wrds_full \
  --output-dir docs/audit

python -m src.reporting.run_wrds_integrity_checks \
  --config configs/wrds_integrity_checks.yaml

python -m src.reporting.run_wrds_visual_report \
  --config configs/wrds_visual_report.yaml

python -m src.reporting.run_experiment_registry \
  --config configs/experiment_registry.yaml

python -m src.reporting.run_manifest \
  --root . \
  --output data/processed/wrds_manifest/run_manifest.json

printf '\nV1.5 WRDS review complete. Key outputs:\n'
printf '  docs/audit/wrds_project_audit_report.md\n'
printf '  data/processed/wrds_integrity/wrds_integrity_report.md\n'
printf '  data/processed/wrds_portfolio_risk/plots/\n'
printf '  docs/wrds_visual_report.md\n'
printf '  data/processed/experiments/experiment_registry_report.md\n'
printf '  data/processed/wrds_manifest/run_manifest.json\n'
