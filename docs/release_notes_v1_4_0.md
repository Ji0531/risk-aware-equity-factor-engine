# GitHub Release Notes — v1.4.0
## Risk-Aware Equity Factor Portfolio Engine — Final Recruiter Package

Positioning: This is not a market-beating claim and not a live-trading claim.

v1.4.0 packages the full public + WRDS project into recruiter-facing artifacts: final evidence index, resume bullets, interview script, and dashboard page.

Recommended conclusion: `portfolio_grade_research_platform_supported_with_limitations`.

## Acceptance

| gate | passed | detail |
| --- | --- | --- |
| previous_reports_exist | True | reports=5 |
| v1_3_acceptance_all_passed | True | rows=10 |
| dashboard_page_present | True | /Users/jiwoonghong/Desktop/risk-aware-equity-factor-engine/dashboard/pages/09_Final_Recruiter_Package.py |
| no_live_trading_claim | True | final package must reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs must say raw WRDS rows are not included |
| pbo_or_overfitting_warning_visible | True | final package should keep overfitting/PBO warning visible |
| recruiter_materials_generated | True | resume and interview docs are generated |

Overall v1.4.0 gate passed: `True`.

## Assets to attach

- `docs/final_recruiter_package.md`
- `docs/project_evidence_index.md`
- `docs/resume_final_bullets.md`
- `docs/interview_final_script.md`
- `docs/v1_4_release_acceptance_summary.csv`

## Limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS rows are not printed, committed, or attached.
- Results are research diagnostics, not investment advice.
- PBO/overfitting warnings remain part of the final narrative.
