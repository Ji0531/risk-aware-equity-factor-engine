# Final Recruiter Package — Risk-Aware Equity Factor Portfolio Engine

## Positioning

I did not just backtest factors; I built a credible research and risk engine.

This is not a market-beating claim and not a live-trading claim. The project is a research-platform artifact showing data lineage, PIT controls, transaction costs, capacity, portfolio/risk diagnostics, validation, WRDS institutional extension, and dashboard/release discipline.

Raw WRDS rows are not included in the repository or release assets. Licensed WRDS rows are not printed, committed, or attached; only aggregate derived diagnostics are used.

## Current conclusion

Recommended conclusion: `wrds_validation_dashboard_supported_with_limitations`.

## Release ladder

- v1.0.0: Public MVP, cost/risk/validation/reporting package.
- v1.1.0: WRDS data + signal institutional extension.
- v1.2.0: WRDS portfolio/risk extension.
- v1.3.0: WRDS validation/dashboard integration.
- v1.4.0: Final recruiter packaging, evidence index, resume/interview materials.

## Acceptance summary

| gate | passed | detail |
| --- | --- | --- |
| previous_reports_exist | True | reports=5 |
| v1_3_acceptance_all_passed | True | rows=10 |
| dashboard_page_present | True | /Users/jiwoonghong/Desktop/risk-aware-equity-factor-engine/dashboard/pages/09_Final_Recruiter_Package.py |
| no_live_trading_claim | True | final package must reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs must say raw WRDS rows are not included |
| pbo_or_overfitting_warning_visible | True | final package should keep overfitting/PBO warning visible |
| recruiter_materials_generated | True | resume and interview docs are generated |

## Recruiter reading order

1. README.md
2. docs/final_recruiter_package.md
3. docs/project_evidence_index.md
4. docs/v1_3_wrds_validation_dashboard_report.md
5. docs/v1_2_wrds_portfolio_risk_report.md
6. docs/v1_1_institutional_report.md
7. docs/model_validation_memo.md

## Limitations retained

- PBO/overfitting warnings are kept visible.
- Public MVP and WRDS institutional routes are compared, not cherry-picked.
- WRDS results are aggregate diagnostics, not a live-trading product.
- The strategy should be described as `supported_with_limitations`, not as deployable alpha.
