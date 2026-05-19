# v1.3.0 WRDS Validation/Dashboard Integration Runbook

## Objective

Integrate v1.1 WRDS signal diagnostics and v1.2 WRDS portfolio/risk diagnostics into a dashboard-ready validation layer.

## Preconditions

- v1.1 WRDS signal activation completed.
- v1.2 WRDS portfolio/risk report generated.
- `docs/v1_2_release_acceptance_summary.csv` has all gates passed.
- Raw WRDS rows remain local-only and are not committed or attached to releases.

## Commands

```bash
pytest -q
python -m src.reporting.run_wrds_validation_dashboard_update --config configs/wrds_validation_dashboard.yaml
bash scripts/v1_3_release_check.sh
streamlit run dashboard/app.py
```

## Outputs

- `docs/v1_3_wrds_validation_dashboard_report.md`
- `docs/release_notes_v1_3_0.md`
- `docs/v1_3_release_acceptance_summary.csv`
- `docs/v1_3_release_checklist.md`
- `data/processed/wrds_validation_dashboard/wrds_validation_dashboard_summary.csv`
- `data/processed/wrds_validation_dashboard/wrds_dashboard_cards.csv`

## Acceptance

- v1.3 release acceptance gates all pass.
- Dashboard page `WRDS Institutional` loads without deprecated Streamlit width warnings.
- Report states this is not a market-beating claim and not a live-trading claim.
- Report states raw/licensed WRDS rows are not included in repository or release assets.
