# GitHub Release Notes — v1.3.0
## Risk-Aware Equity Factor Portfolio Engine — WRDS Validation/Dashboard Integration

Positioning: This is not a market-beating claim and not a live-trading claim.

v1.3.0 integrates the WRDS institutional signal and portfolio/risk outputs into a dashboard-ready validation layer.

Recommended conclusion: `wrds_validation_dashboard_supported_with_limitations`.

## Acceptance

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

Overall v1.3.0 gate passed: `True`.

## Summary

| wrds_signal_rows | wrds_n_securities | mean_value_coverage | mean_quality_coverage | portfolio_metric_rows | portfolio_acceptance_rows | portfolio_acceptance_all_passed | v1_2_release_all_passed | public_vs_wrds_portfolio_rows | best_wrds_gross_sharpe_strategy | best_wrds_gross_sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 688455 | 7786 | 0.8871858397315233 | 0.9371135419913186 | 30 | 8 | True | True | 2 | wrds_rank_lowvol_long_only | 1.0355884695529634 |

## Assets to attach

- `docs/v1_3_wrds_validation_dashboard_report.md`
- `docs/release_notes_v1_3_0.md`
- `docs/v1_3_release_acceptance_summary.csv`

## Limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS rows are not printed, committed, or attached.
- Dashboard output is aggregate diagnostics only.
- Results are research diagnostics, not investment advice.
