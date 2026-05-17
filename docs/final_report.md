# Risk-Aware Equity Factor Portfolio Engine

**From Alpha Signals to Cost-Aware Portfolio Risk Validation**

Prepared as a recruiting-ready research report. This document is generated from local processed artifacts and should be regenerated after any pipeline change.

## Executive Summary

This project is not a market-beating strategy claim. It is a small institutional-style research platform that tests whether established equity factor ideas remain credible after point-in-time data checks, transaction costs, capacity, constrained portfolio construction, risk attribution, VaR/ES, stress testing, conservative regime overlays, and validation diagnostics.

The overall validation gate passed with conclusion `research_supported_with_limitations`. 7 of 8 dimensions passed. This supports a research-platform conclusion, not a live-trading claim.

The PBO-style proxy was `0.5857`. The pbo dimension failed, which warns that in-sample winner selection may not rank well out of sample.

Recommended positioning:

```text
I did not just backtest factors; I built a credible research and risk engine.
```

## Pre-registered research questions

1. **Signal validity:** Do factor signals show positive IC or spread returns after winsorization, z-scoring, and sector-aware preprocessing?
2. **Implementation validity:** Do portfolios retain meaningful performance after costs, turnover, and capacity constraints?
3. **Risk validity:** Does risk-aware construction reduce drawdown, tail loss, and unintended exposures versus naive rank weighting?
4. **Regime overlay validity:** Does conservative exposure scaling improve downside risk without relying on aggressive factor timing?
5. **Robustness:** Are results stable across subperiods, cost assumptions, validation splits, and portfolio specifications?

## Validation acceptance summary

| dimension | passed | metric | value | overall_validation_gate_passed | recommended_conclusion |
| --- | --- | --- | --- | --- | --- |
| subperiod_stability | True | positive_sharpe_fraction | 1.000000 | True | research_supported_with_limitations |
| transaction_cost_sensitivity | True | average_sharpe_decay_from_gross | 0.010794 | True | research_supported_with_limitations |
| optimizer_feasibility | True | all_optimizer_rows_passed | 1.000000 | True | research_supported_with_limitations |
| risk_reporting_completeness | True | all_risk_rows_passed | 1.000000 | True | research_supported_with_limitations |
| regime_overlay_ablation | True | regime_passed_or_failure_memo_exists | 1.000000 | True | research_supported_with_limitations |
| purged_cv_leakage_control | True | purge_embargo_no_overlap | 1.000000 | True | research_supported_with_limitations |
| bootstrap_uncertainty | True | bootstrap_rows_generated | 40.000000 | True | research_supported_with_limitations |
| pbo_proxy | False | pbo_proxy_fraction_below_median_oos | 0.585714 | True | research_supported_with_limitations |

## Headline performance and risk table

| strategy | cost_tier | annualized_return | annualized_volatility | sharpe | max_drawdown | var_95 | es_95 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| equal_weight | gross | 0.200108 | 0.174586 | 1.132685 | -0.315207 | 0.016101 | 0.026342 |
| equal_weight | linear_net | 0.200065 | 0.174584 | 1.132493 | -0.315207 | 0.016101 | 0.026342 |
| equal_weight | spread_net | 0.200012 | 0.174582 | 1.132249 | -0.315207 | 0.016101 | 0.026342 |
| equal_weight | impact_net | 0.200001 | 0.174581 | 1.132199 | -0.315207 | 0.016101 | 0.026342 |
| equal_weight | capacity_adjusted | 0.196983 | 0.174580 | 1.117771 | -0.315366 | 0.016111 | 0.026352 |
| rank_composite_long_only | gross | 0.183121 | 0.163725 | 1.109414 | -0.316670 | 0.015173 | 0.024429 |
| rank_composite_long_only | linear_net | 0.182077 | 0.163722 | 1.104039 | -0.316723 | 0.015194 | 0.024434 |
| rank_composite_long_only | spread_net | 0.181026 | 0.163719 | 1.098621 | -0.316770 | 0.015194 | 0.024440 |
| rank_composite_long_only | impact_net | 0.180932 | 0.163720 | 1.098133 | -0.316777 | 0.015194 | 0.024441 |
| rank_momentum_long_only | gross | 0.195988 | 0.179495 | 1.087424 | -0.326670 | 0.016684 | 0.026885 |
| rank_lowvol_long_only | gross | 0.169343 | 0.155614 | 1.083619 | -0.310183 | 0.014128 | 0.023105 |
| rank_composite_long_only | capacity_adjusted | 0.177783 | 0.163721 | 1.081807 | -0.316949 | 0.015204 | 0.024453 |

## Transaction cost and capacity evidence

The cost layer reports gross, linear-net, spread-net, impact-net, and capacity-adjusted tiers. These results are used as implementability diagnostics rather than post-hoc performance decoration.

| strategy | cost_tier | annualized_return | annualized_volatility | sharpe | max_drawdown |
| --- | --- | --- | --- | --- | --- |
| equal_weight | gross | 0.200108 | 0.174586 | 1.132685 | -0.315207 |
| equal_weight | linear_net | 0.200065 | 0.174584 | 1.132493 | -0.315207 |
| equal_weight | spread_net | 0.200012 | 0.174582 | 1.132249 | -0.315207 |
| equal_weight | impact_net | 0.200001 | 0.174581 | 1.132199 | -0.315207 |
| equal_weight | capacity_adjusted | 0.196983 | 0.174580 | 1.117771 | -0.315366 |
| rank_composite_long_only | gross | 0.183121 | 0.163725 | 1.109414 | -0.316670 |
| rank_composite_long_only | linear_net | 0.182077 | 0.163722 | 1.104039 | -0.316723 |
| rank_composite_long_only | spread_net | 0.181026 | 0.163719 | 1.098621 | -0.316770 |
| rank_composite_long_only | impact_net | 0.180932 | 0.163720 | 1.098133 | -0.316777 |
| rank_composite_long_only | capacity_adjusted | 0.177783 | 0.163721 | 1.081807 | -0.316949 |
| rank_lowvol_long_only | gross | 0.169343 | 0.155614 | 1.083619 | -0.310183 |
| rank_lowvol_long_only | linear_net | 0.168665 | 0.155612 | 1.079899 | -0.310224 |
| rank_lowvol_long_only | spread_net | 0.168071 | 0.155609 | 1.076649 | -0.310257 |
| rank_lowvol_long_only | impact_net | 0.168015 | 0.155610 | 1.076340 | -0.310261 |
| rank_lowvol_long_only | capacity_adjusted | 0.164980 | 0.155611 | 1.059606 | -0.310429 |

## Regime overlay ablation

The regime overlay is conservative: it scales exposure in prior-risk states and is not used as a next-regime alpha forecast. The correct interpretation is return sacrifice versus downside improvement.

| strategy | cost_tier | annualized_return_delta | sharpe_delta | max_drawdown_delta | es_95_delta | passed |
| --- | --- | --- | --- | --- | --- | --- |
| equal_weight | capacity_adjusted | -0.016092 | 0.036152 | 0.049526 | -0.002698 | True |
| equal_weight | gross | -0.016242 | 0.037487 | 0.049502 | -0.002698 | True |
| equal_weight | impact_net | -0.016240 | 0.037435 | 0.049502 | -0.002698 | True |
| equal_weight | linear_net | -0.016241 | 0.037467 | 0.049502 | -0.002698 | True |
| equal_weight | spread_net | -0.016240 | 0.037440 | 0.049502 | -0.002698 | True |
| rank_composite_long_only | capacity_adjusted | -0.014555 | 0.035383 | 0.050805 | -0.002499 | True |
| rank_composite_long_only | gross | -0.014815 | 0.037793 | 0.050752 | -0.002497 | True |
| rank_composite_long_only | impact_net | -0.014711 | 0.036817 | 0.050777 | -0.002498 | True |
| rank_composite_long_only | linear_net | -0.014766 | 0.037324 | 0.050765 | -0.002497 | True |
| rank_composite_long_only | spread_net | -0.014717 | 0.036849 | 0.050776 | -0.002498 | True |
| rank_lowvol_long_only | capacity_adjusted | -0.012702 | 0.045023 | 0.051208 | -0.002544 | True |
| rank_lowvol_long_only | gross | -0.012911 | 0.047248 | 0.051163 | -0.002542 | True |
| rank_lowvol_long_only | impact_net | -0.012848 | 0.046598 | 0.051182 | -0.002543 | True |
| rank_lowvol_long_only | linear_net | -0.012877 | 0.046924 | 0.051173 | -0.002542 | True |
| rank_lowvol_long_only | spread_net | -0.012852 | 0.046618 | 0.051181 | -0.002543 | True |

## PBO-style overfitting warning

| metric | n_splits | n_candidates | pbo_proxy | median_oos_rank_pct | mean_in_sample_metric | mean_oos_metric |
| --- | --- | --- | --- | --- | --- | --- |
| sharpe | 70 | 52 | 0.585714 | 0.375000 | 1.308045 | 1.181828 |

A failed PBO-style proxy is intentionally retained. It prevents overclaiming and belongs in the failure-case appendix.

## Artifact completeness

| artifact | path | required | exists | size_bytes |
| --- | --- | --- | --- | --- |
| signal_ic_summary | data/processed/signals/signal_ic_summary.csv | False | True | 2455 |
| quintile_spreads | data/processed/signals/quintile_spreads.csv | False | True | 264430 |
| signal_missingness | data/processed/signals/signal_missingness.csv | False | True | 38397 |
| signal_turnover | data/processed/signals/signal_turnover.csv | False | True | 288 |
| baseline_metrics | data/processed/backtests/baseline_metrics.csv | False | True | 1985 |
| cost_tier_metrics | data/processed/costs_capacity/baseline_metrics_cost_tiers.csv | False | True | 4749 |
| cost_drag_by_source | data/processed/costs_capacity/cost_drag_by_source.csv | False | True | 1558 |
| adv_usage | data/processed/costs_capacity/adv_usage.csv | False | True | 649 |
| capacity_summary | data/processed/costs_capacity/capacity_summary.csv | False | True | 380 |
| capacity_curve | data/processed/costs_capacity/capacity_curve.csv | False | True | 4914 |
| optimized_metrics | data/processed/optimized/optimized_metrics.csv | False | True | 1589 |
| optimizer_acceptance | data/processed/optimized/optimizer_acceptance_summary.csv | False | True | 585 |
| risk_acceptance | data/processed/risk/risk_acceptance_summary.csv | False | True | 2445 |
| risk_performance | data/processed/risk/risk_performance_summary.csv | False | True | 7670 |
| tail_risk | data/processed/risk/tail_risk_summary.csv | False | True | 3877 |
| var_exceptions | data/processed/risk/var_exception_summary.csv | False | True | 5948 |
| factor_attribution | data/processed/risk/factor_attribution_full_sample.csv | False | True | 10594 |
| stress_losses | data/processed/risk/stress_scenario_losses.csv | False | True | 14714 |
| sector_exposures | data/processed/risk/sector_exposures.csv | False | True | 466597 |
| regime_state_summary | data/processed/regime/regime_state_summary.csv | False | True | 531 |
| regime_ablation | data/processed/regime/regime_overlay_ablation.csv | False | True | 22685 |
| regime_acceptance | data/processed/regime/regime_acceptance_summary.csv | False | True | 5465 |
| momentum_crash_filter | data/processed/regime/momentum_crash_filter_report.csv | False | True | 882 |
| hmm_diagnostic | data/processed/regime/hmm_diagnostic_report.csv | False | True | 199 |
| validation_acceptance | data/processed/validation/validation_acceptance_summary.csv | True | True | 1726 |
| validation_subperiod | data/processed/validation/validation_subperiod_performance.csv | False | True | 76957 |
| validation_cost_sensitivity | data/processed/validation/validation_transaction_cost_sensitivity.csv | False | True | 2331 |
| validation_purged_cv | data/processed/validation/validation_purged_cv_summary.csv | False | True | 554 |
| validation_bootstrap | data/processed/validation/validation_bootstrap_summary.csv | False | True | 11846 |
| validation_pbo | data/processed/validation/validation_pbo_proxy.csv | False | True | 173 |

## Known limitations

- Public MVP universe uses current liquid large caps; survivorship and universe-selection limitations must be disclosed.
- Value and quality factors remain deferred until filing-date anchored fundamentals are integrated through WRDS/Compustat/CCM or conservative public filings.
- Cost and impact models are proxies, not broker execution records.
- Capacity estimates depend on simplified ADV and impact assumptions.
- Regime overlay is a downside-control experiment, not an alpha-timing engine.
- Validation passed overall, but the failed PBO proxy requires the conclusion to remain `research_supported_with_limitations`.

## Go/no-go decision

**Decision:** Research-supported with limitations.

The platform is suitable as a recruiting artifact and research engine. It is not suitable for live deployment without WRDS survivorship-free replication, filing-date anchored fundamentals, execution-data calibration, additional out-of-sample testing, and formal monitoring.
