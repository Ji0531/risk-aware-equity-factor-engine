# v1.3.0 Release Checklist

- [ ] `pytest -q` passes.
- [ ] `python -m src.reporting.run_wrds_validation_dashboard_update --config configs/wrds_validation_dashboard.yaml` succeeds.
- [ ] `bash scripts/v1_3_release_check.sh` passes.
- [ ] Dashboard page `dashboard/pages/08_WRDS_Institutional.py` loads locally.
- [ ] Release notes state this is not a live-trading claim.
- [ ] Release assets include only reports/acceptance summaries, not raw WRDS data.

## Acceptance rows

| gate | passed | detail |
| --- | --- | --- |
| wrds_signal_panel_large_enough | True | signal_rows=688455 |
| wrds_security_count_large_enough | True | n_securities=7786 |
| wrds_value_coverage_positive | True | mean_value_coverage=0.8871858397315233 |
| wrds_quality_coverage_positive | True | mean_quality_coverage=0.9371135419913186 |
| v1_2_release_gate_passed | True | v1_2_release_all_passed=True |
| wrds_portfolio_acceptance_passed | True | portfolio_acceptance_all_passed=True |
| public_vs_wrds_portfolio_comparison_present | True | comparison_rows=2 |
| dashboard_page_present | True | /Users/jiwoonghong/Desktop/risk-aware-equity-factor-engine/dashboard/pages/08_WRDS_Institutional.py |
| no_live_trading_claim | True | report/release notes reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs state raw/licensed WRDS rows are not included |
