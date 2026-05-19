# GitHub Release Notes — v1.2.0

## Risk-Aware Equity Factor Portfolio Engine — WRDS Portfolio/Risk Extension

**Positioning:** This is not a market-beating claim and not a live-trading claim.

v1.2.0 extends the v1.1.0 WRDS institutional signal route into portfolio/risk diagnostics. It evaluates aggregate WRDS portfolio behavior, cost/risk metrics, rebalance diagnostics, and public-MVP-vs-WRDS portfolio comparisons.

Recommended conclusion: `wrds_portfolio_risk_supported_with_limitations`.

## Acceptance

| gate | passed | detail |
| --- | --- | --- |
| portfolio_acceptance_all_passed | True | rows=8 |
| portfolio_metrics_generated | True | metric_rows=30 |
| public_vs_wrds_portfolio_comparison_generated | True | comparison_rows=2 |
| tail_risk_metrics_present | True | requires var_95 and es_95 columns in wrds_portfolio_metrics.csv |
| no_live_trading_claim | True | report must explicitly reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs must say raw WRDS rows are not included |

Overall v1.2.0 gate passed: `True`.

## Assets to attach

- `docs/v1_2_wrds_portfolio_risk_report.md`
- `docs/v1_2_model_validation_addendum.md`
- `docs/release_notes_v1_2_0.md`
- `docs/v1_2_release_acceptance_summary.csv`

## Limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS raw rows are not printed, committed, or attached to the release.
- Results are research diagnostics, not investment advice.
- Any apparent WRDS improvement over the public MVP must be interpreted as evidence of stronger data lineage and broader universe coverage, not proof of deployable alpha.
