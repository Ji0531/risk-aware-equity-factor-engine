# v1.2.0 Release Checklist

- [ ] `pytest -q` passes.
- [ ] `python -m src.reporting.run_wrds_portfolio_report_update --config configs/wrds_portfolio_release.yaml` succeeds.
- [ ] `bash scripts/v1_2_release_check.sh` succeeds.
- [ ] `docs/v1_2_wrds_portfolio_risk_report.md` exists.
- [ ] `docs/v1_2_model_validation_addendum.md` exists.
- [ ] `docs/release_notes_v1_2_0.md` exists.
- [ ] `docs/v1_2_release_acceptance_summary.csv` exists and all gates pass or failures are explicitly documented.
- [ ] Raw WRDS rows are not included in the repository or release assets.
- [ ] No raw WRDS licensed rows are committed or attached.
- [ ] Release notes say this is not a live-trading claim and not a market-beating claim.
- [ ] GitHub Actions CI is green.
- [ ] GitHub Release v1.2.0 is published with aggregate report assets only.
