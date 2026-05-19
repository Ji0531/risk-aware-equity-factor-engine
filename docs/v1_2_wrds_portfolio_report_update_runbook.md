# v1.2.0 WRDS Portfolio/Risk Report Update Runbook

## Purpose

Generate v1.2.0 release-ready institutional portfolio/risk reports from aggregate artifacts only.

## Commands

```bash
python -m src.reporting.run_wrds_portfolio_report_update \
  --config configs/wrds_portfolio_release.yaml

bash scripts/v1_2_release_check.sh
```

## Generated files

- `docs/v1_2_wrds_portfolio_risk_report.md`
- `docs/v1_2_model_validation_addendum.md`
- `docs/release_notes_v1_2_0.md`
- `docs/v1_2_release_acceptance_summary.csv`
- `docs/v1_2_release_checklist.md`

## Data policy

Do not commit or attach raw WRDS licensed rows. Only aggregate diagnostics and derived reports may be included in the release.
