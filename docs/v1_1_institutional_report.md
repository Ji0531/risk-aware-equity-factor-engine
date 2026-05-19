# v1.1.0 Institutional WRDS Extension Report

## Executive summary

The v1.1.0 extension upgrades the public MVP route into an institutional WRDS route using CRSP prices, Compustat fundamentals, and CCM links. It reports only aggregate diagnostics and does not print or redistribute licensed WRDS rows.

Recommended conclusion: `institutional_extension_supported_with_limitations`.

This is not a market-beating claim and not a live-trading claim. It is evidence that the research engine can ingest institutional data, enforce PIT controls, activate filing-date-safe fundamentals, and compare public vs WRDS signal behavior.

## v1.1.0 release acceptance

| gate | passed | detail |
| --- | --- | --- |
| comparison_acceptance_all_passed | True | rows=6 |
| wrds_value_coverage_positive | True | mean_value_coverage=0.8872 |
| wrds_quality_coverage_positive | True | mean_quality_coverage=0.9371 |
| wrds_pit_audit_no_failures | True | failed_rows=0 |
| no_live_trading_claim | True | report states this is not live-trading advice or a market-beating claim |

## Public vs WRDS panel summary

| route | signal_rows | n_signal_dates | n_securities | mean_value_coverage | mean_quality_coverage | has_signal_panel |
| --- | --- | --- | --- | --- | --- | --- |
| public_mvp | 9631 | 197 | 50 | 0 | 0 | True |
| wrds_institutional | 688455 | 180 | 7786 | 0.887186 | 0.937114 | True |

## Public vs WRDS comparison acceptance

| gate | passed | detail |
| --- | --- | --- |
| public_ic_artifact_exists | True | data/processed/signals/signal_ic_summary.csv |
| wrds_ic_artifact_exists | True | data/processed/signals_wrds_full/signal_ic_summary.csv |
| wrds_value_coverage | True | mean_value_coverage=0.8872 |
| wrds_quality_coverage | True | mean_quality_coverage=0.9371 |
| wrds_pit_audit_no_failures | True | failed_pit_rows=0 |
| ic_comparison_generated | True | ic_rows=24 |

## WRDS PIT audit summary

| run_id | source_table | feature_name | passed | n |
| --- | --- | --- | --- | --- |
| v1.1_wrds | fundamentals_pti | fundamentals_pti | True | 110815 |

## DuckDB aggregate counts

| metric | value |
| --- | --- |
| wrds_security_ids | 7810 |
| wrds_price_rows | 14433729 |
| wrds_fundamentals_rows | 614630 |
| wrds_signal_rows | 688455 |
| wrds_value_non_missing | 609031 |
| wrds_quality_non_missing | 643442 |
| wrds_pit_failures | 0 |

## First IC comparison rows

| signal | horizon_months | public_pearson_mean | public_pearson_t_stat | public_rank_ic_mean | public_rank_ic_t_stat | public_rank_ic_hit_rate | public_n_dates | public_avg_names | wrds_pearson_mean | wrds_pearson_t_stat | wrds_rank_ic_mean | wrds_rank_ic_t_stat | wrds_rank_ic_hit_rate | wrds_n_dates | wrds_avg_names | delta_pearson_mean | delta_rank_ic_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| composite_score | 1 | -0.0506583 | -2.38845 | -0.0320263 | -1.71496 | 0.447368 | 190 | 47.1117 | 0.0185852 | 2.66167 | 0.0713486 | 9.71939 | 0.789773 | 176 | 3592.4 | 0.0692435 | 0.103375 |
| composite_score | 3 | -0.101355 | -4.55765 | -0.0686554 | -3.72801 | 0.382979 | 188 | 46.6041 | 0.0163224 | 2.07736 | 0.0903452 | 11.5994 | 0.850575 | 174 | 3508.84 | 0.117677 | 0.159001 |
| composite_score | 6 | -0.14112 | -6.22083 | -0.0815306 | -4.34237 | 0.389189 | 185 | 45.8426 | 0.00234564 | 0.290649 | 0.105916 | 13.4964 | 0.888889 | 171 | 3385.83 | 0.143466 | 0.187447 |
| composite_score | 12 | -0.191597 | -8.41461 | -0.119392 | -6.60344 | 0.357542 | 179 | 44.3198 | -0.0176966 | -2.24341 | 0.109672 | 13.8056 | 0.89697 | 165 | 3150.09 | 0.173901 | 0.229064 |
| liquidity_z | 1 | -0.0598611 | -3.6715 | -0.0469294 | -3.30211 | 0.373057 | 193 | 47.8782 | -0.00158671 | -0.352942 | 0.0500578 | 6.85689 | 0.681818 | 176 | 3649.94 | 0.0582744 | 0.0969872 |
| liquidity_z | 3 | -0.100431 | -5.92043 | -0.0795171 | -5.38519 | 0.335079 | 191 | 47.3706 | -0.00260017 | -0.676629 | 0.0629441 | 10.0796 | 0.764368 | 174 | 3565.4 | 0.0978304 | 0.142461 |
| liquidity_z | 6 | -0.134544 | -7.8711 | -0.103134 | -7.99027 | 0.271277 | 188 | 46.6091 | -0.00802017 | -2.24139 | 0.0717727 | 11.2743 | 0.807018 | 171 | 3440.48 | 0.126524 | 0.174907 |
| liquidity_z | 12 | -0.176725 | -9.94458 | -0.136576 | -10.4574 | 0.208791 | 182 | 45.0863 | -0.0151042 | -4.44934 | 0.0812589 | 12.4017 | 0.854545 | 165 | 3198.42 | 0.161621 | 0.217835 |
| lowvol_z | 1 | -0.0820646 | -3.31421 | -0.0503584 | -2.31798 | 0.415789 | 190 | 47.1117 | 0.0204387 | 2.1629 | 0.101713 | 8.3799 | 0.763006 | 173 | 3516.23 | 0.102503 | 0.152071 |
| lowvol_z | 3 | -0.1476 | -5.74644 | -0.094587 | -4.33873 | 0.329787 | 188 | 46.6041 | 0.0226581 | 2.22335 | 0.137504 | 11.0387 | 0.853801 | 171 | 3433.33 | 0.170258 | 0.232091 |
| lowvol_z | 6 | -0.201927 | -7.97826 | -0.12377 | -5.82061 | 0.286486 | 185 | 45.8426 | 0.0118541 | 1.14271 | 0.170607 | 13.191 | 0.845238 | 168 | 3311.31 | 0.213781 | 0.294377 |
| lowvol_z | 12 | -0.27211 | -10.5211 | -0.184546 | -7.94005 | 0.256983 | 179 | 44.3198 | -0.00444503 | -0.421548 | 0.194736 | 14.1718 | 0.882716 | 162 | 3075.41 | 0.267665 | 0.379282 |
| momentum_z | 1 | 0.0479454 | 2.28369 | 0.0171445 | 0.877796 | 0.538043 | 184 | 45.5888 | 0.0137817 | 2.03062 | 0.0590054 | 6.28094 | 0.714286 | 168 | 3284.91 | -0.0341637 | 0.0418609 |
| momentum_z | 3 | 0.0584162 | 2.70394 | 0.0206644 | 1.10288 | 0.582418 | 182 | 45.0812 | 0.0144947 | 2.25426 | 0.0742585 | 8.22833 | 0.789157 | 166 | 3205.6 | -0.0439215 | 0.053594 |
| momentum_z | 6 | 0.0677226 | 3.09341 | 0.0291271 | 1.54408 | 0.581006 | 179 | 44.3198 | 0.00281364 | 0.490918 | 0.0854469 | 9.25239 | 0.852761 | 163 | 3088.91 | -0.0649089 | 0.0563198 |
| momentum_z | 12 | 0.0636591 | 2.72392 | 0.03451 | 1.90516 | 0.537572 | 173 | 42.797 | -0.0230386 | -3.9431 | 0.080974 | 8.08525 | 0.853503 | 157 | 2865.86 | -0.0866977 | 0.0464639 |
| quality_z | 1 |  |  |  |  |  | 0 | 0 | -0.00399468 | -1.08327 | -0.00522266 | -0.990194 | 0.460674 | 178 | 3534.84 |  |  |
| quality_z | 3 |  |  |  |  |  | 0 | 0 | -0.0118971 | -2.92537 | -0.0142701 | -2.22121 | 0.443182 | 176 | 3455.68 |  |  |
| quality_z | 6 |  |  |  |  |  | 0 | 0 | -0.0195305 | -4.66523 | -0.0246622 | -3.29272 | 0.393064 | 173 | 3338.88 |  |  |
| quality_z | 12 |  |  |  |  |  | 0 | 0 | -0.0306483 | -8.18959 | -0.0371897 | -4.83392 | 0.341317 | 167 | 3112.86 |  |  |
| value_z | 1 |  |  |  |  |  | 0 | 0 | 0.0107152 | 1.89732 | -0.00154929 | -0.201016 | 0.438202 | 178 | 3348.34 |  |  |
| value_z | 3 |  |  |  |  |  | 0 | 0 | 0.0133365 | 2.4145 | -2.26405e-06 | -0.000279693 | 0.488636 | 176 | 3278.02 |  |  |
| value_z | 6 |  |  |  |  |  | 0 | 0 | 0.0132924 | 2.51298 | 0.00529343 | 0.595468 | 0.462428 | 173 | 3173.13 |  |  |
| value_z | 12 |  |  |  |  |  | 0 | 0 | 0.0244948 | 3.9523 | 0.0148844 | 1.40863 | 0.497006 | 167 | 2966.98 |  |  |

## Interpretation notes

- Public MVP remains useful as an engine-validation route but has current-constituent and no-fundamental limitations.
- WRDS institutional route materially increases breadth and enables value/quality signals from PIT fundamentals.
- Positive WRDS rank ICs do not by themselves prove deployable alpha. They justify the next stage: WRDS portfolio backtests, cost/capacity, risk attribution, and validation under the same discipline used in v1.0.0.
- Negative or weak value/quality components must remain documented rather than tuned away.
