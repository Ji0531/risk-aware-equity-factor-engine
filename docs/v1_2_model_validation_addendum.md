# v1.2.0 Model Validation Addendum — WRDS Portfolio/Risk Extension

## Scope

This addendum validates the WRDS portfolio/risk extension. It covers aggregate portfolio weights, returns, metrics, public-vs-WRDS comparison, and release-language controls.

## Validation result

| gate | passed | detail |
| --- | --- | --- |
| portfolio_acceptance_all_passed | True | rows=8 |
| portfolio_metrics_generated | True | metric_rows=30 |
| public_vs_wrds_portfolio_comparison_generated | True | comparison_rows=2 |
| tail_risk_metrics_present | True | requires var_95 and es_95 columns in wrds_portfolio_metrics.csv |
| no_live_trading_claim | True | report must explicitly reject live-trading claims |
| no_wrds_raw_rows_in_release | False | release docs must say raw WRDS rows are not included |

The following gates failed and must be documented before claiming v1.2.0 support:

| gate | passed | detail |
| --- | --- | --- |
| no_wrds_raw_rows_in_release | False | release docs must say raw WRDS rows are not included |

## Required limitations

- This is not a live-trading claim.
- This is not a market-beating claim.
- Licensed WRDS raw rows are not included in the repository or release assets.
- Portfolio results are aggregate research diagnostics and should be interpreted with model-risk context.
