# v1.1.0 Model Validation Addendum

## Purpose

This addendum documents the institutional WRDS extension. It covers CRSP/Compustat/CCM ingestion, PIT fundamentals, value/quality activation, and public-vs-WRDS comparison.

## Controls

- Licensed WRDS rows are not printed, exported, or committed.
- Fundamentals are linked through CCM and filtered through filing-date-safe PIT logic.
- Value and quality are enabled only after WRDS PIT audit passes.
- v1.1.0 remains a research extension, not live-trading advice.

## Release acceptance

| gate | passed | detail |
| --- | --- | --- |
| comparison_acceptance_all_passed | True | rows=6 |
| wrds_value_coverage_positive | True | mean_value_coverage=0.8872 |
| wrds_quality_coverage_positive | True | mean_quality_coverage=0.9371 |
| wrds_pit_audit_no_failures | True | failed_rows=0 |
| no_live_trading_claim | True | report states this is not live-trading advice or a market-beating claim |

## Aggregate DuckDB counts

| metric | value |
| --- | --- |
| wrds_security_ids | 7810 |
| wrds_price_rows | 14433729 |
| wrds_fundamentals_rows | 614630 |
| wrds_signal_rows | 688455 |
| wrds_value_non_missing | 609031 |
| wrds_quality_non_missing | 643442 |
| wrds_pit_failures | 0 |

## Remaining model risk

- WRDS signal evidence must be carried through portfolio construction, costs, capacity, risk attribution, and validation before any stronger conclusion is made.
- Any apparent improvement over public MVP may reflect universe breadth, survivorship corrections, or Compustat coverage rather than alpha model superiority.
