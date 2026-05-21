# WRDS Visual Report

This report visualizes aggregate WRDS portfolio, cost, signal, risk, and acceptance diagnostics.
WRDS raw rows are kept out of this report; charts use aggregate outputs.

## Summary

| item | value | detail |
| --- | --- | --- |
| best_sharpe_strategy | wrds_rank_lowvol_long_only | 1.03559 |
| best_return_strategy | wrds_rank_value_long_only | 0.194466 |
| acceptance_passed | 8/8 | aggregate gates |
| metrics_rows | 30 | aggregate artifact rows |
| daily_returns_rows | 110350 | aggregate artifact rows |
| wealth_rows | 110350 | aggregate artifact rows |
| rebalance_rows | 1080 | aggregate artifact rows |
| acceptance_rows | 8 | aggregate artifact rows |
| public_vs_wrds_rows | 2 | aggregate artifact rows |
| signal_ic_summary_rows | 24 | aggregate artifact rows |
| signal_turnover_rows | 6 | aggregate artifact rows |
| signal_coverage_rows | 180 | aggregate artifact rows |

## Cumulative wealth

![Cumulative wealth](../data/processed/wrds_portfolio_risk/plots/cumulative_wealth_gross.png)

## Drawdown

![Drawdown](../data/processed/wrds_portfolio_risk/plots/drawdown_gross.png)

## Sharpe comparison

![Sharpe comparison](../data/processed/wrds_portfolio_risk/plots/sharpe_bar.png)

## Annualized return comparison

![Annualized return comparison](../data/processed/wrds_portfolio_risk/plots/annualized_return_bar.png)

## Return vs volatility

![Return vs volatility](../data/processed/wrds_portfolio_risk/plots/return_vs_volatility.png)

## Sharpe by cost tier

![Sharpe by cost tier](../data/processed/wrds_portfolio_risk/plots/cost_tier_sharpe.png)

## Annualized return by cost tier

![Annualized return by cost tier](../data/processed/wrds_portfolio_risk/plots/cost_tier_return.png)

## Tail risk

![Tail risk](../data/processed/wrds_portfolio_risk/plots/var_es_comparison.png)

## Turnover

![Turnover](../data/processed/wrds_portfolio_risk/plots/turnover_by_strategy.png)

## Signal IC heatmap

![Signal IC heatmap](../data/processed/wrds_portfolio_risk/plots/ic_rank_heatmap.png)

## Average signal IC

![Average signal IC](../data/processed/wrds_portfolio_risk/plots/ic_summary_rank_ic.png)

## Public vs WRDS

![Public vs WRDS](../data/processed/wrds_portfolio_risk/plots/public_vs_wrds.png)

## Acceptance gates

![Acceptance gates](../data/processed/wrds_portfolio_risk/plots/acceptance_gates.png)

## Top metric rows

| strategy | cost_tier | n_days | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | var_95 | es_95 | var_99 | es_99 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wrds_rank_lowvol_long_only | gross | 3629 | 0.139606 | 0.134809 | 1.03559 | -0.348764 | 6.56621 | 0.0113407 | 0.0196955 | 0.0222524 | 0.0369686 |
| wrds_rank_lowvol_long_only | linear_net | 3629 | 0.138895 | 0.134811 | 1.03029 | -0.348798 | 6.50741 | 0.0113407 | 0.0197006 | 0.0222969 | 0.0369797 |
| wrds_rank_lowvol_long_only | spread_net | 3629 | 0.137828 | 0.134815 | 1.02235 | -0.34885 | 6.4202 | 0.0113457 | 0.0197083 | 0.0222969 | 0.0369964 |
| wrds_rank_lowvol_long_only | impact_net | 3629 | 0.135698 | 0.134824 | 1.00648 | -0.348954 | 6.24923 | 0.0113942 | 0.019724 | 0.0222969 | 0.0370299 |
| wrds_rank_lowvol_long_only | capacity_adjusted | 3629 | 0.132155 | 0.134846 | 0.980043 | -0.349127 | 5.97428 | 0.0113967 | 0.0197521 | 0.0222969 | 0.0370855 |
| wrds_rank_value_long_only | gross | 3736 | 0.194466 | 0.214175 | 0.907977 | -0.472452 | 13.9359 | 0.0192963 | 0.0295202 | 0.0317199 | 0.0505068 |
| wrds_rank_value_long_only | linear_net | 3736 | 0.193616 | 0.214172 | 0.904023 | -0.47301 | 13.7896 | 0.0192963 | 0.0295256 | 0.0317199 | 0.0505126 |
| wrds_rank_value_long_only | spread_net | 3736 | 0.192342 | 0.214167 | 0.898095 | -0.473846 | 13.5729 | 0.0192963 | 0.0295336 | 0.0317199 | 0.0505214 |
| wrds_rank_value_long_only | impact_net | 3736 | 0.189797 | 0.214159 | 0.886245 | -0.475514 | 13.1497 | 0.0192963 | 0.0295497 | 0.0317199 | 0.0505389 |
| wrds_rank_value_long_only | capacity_adjusted | 3736 | 0.185567 | 0.214152 | 0.866517 | -0.478283 | 12.4733 | 0.0193293 | 0.0295766 | 0.0317199 | 0.050568 |
| wrds_rank_composite_long_only | gross | 3692 | 0.140389 | 0.186363 | 0.753309 | -0.394414 | 6.85287 | 0.0176843 | 0.0272597 | 0.0306382 | 0.0458236 |
| wrds_rank_composite_long_only | linear_net | 3692 | 0.138859 | 0.18636 | 0.745108 | -0.395575 | 6.71937 | 0.0176843 | 0.0272706 | 0.0306382 | 0.0458307 |
| wrds_rank_composite_long_only | spread_net | 3692 | 0.136567 | 0.186358 | 0.73282 | -0.397312 | 6.52394 | 0.0176843 | 0.027287 | 0.0306382 | 0.0458414 |
| wrds_rank_composite_long_only | impact_net | 3692 | 0.131995 | 0.186358 | 0.708289 | -0.400772 | 6.14988 | 0.0176977 | 0.0273207 | 0.0306768 | 0.0458629 |
| wrds_rank_quality_long_only | gross | 3736 | 0.133917 | 0.200234 | 0.668804 | -0.463611 | 6.44452 | 0.0198048 | 0.0293596 | 0.0323904 | 0.046566 |
| wrds_rank_composite_long_only | capacity_adjusted | 3692 | 0.124414 | 0.186375 | 0.667544 | -0.406497 | 5.57323 | 0.0176977 | 0.0273791 | 0.0310156 | 0.0459354 |
| wrds_rank_quality_long_only | linear_net | 3736 | 0.132761 | 0.200236 | 0.663022 | -0.464287 | 6.34774 | 0.0198048 | 0.0293671 | 0.0323904 | 0.046575 |
| wrds_rank_quality_long_only | spread_net | 3736 | 0.131027 | 0.200239 | 0.654354 | -0.465299 | 6.20525 | 0.0198048 | 0.0293783 | 0.0323904 | 0.0465885 |
| wrds_equal_weight | gross | 3755 | 0.126896 | 0.198431 | 0.639497 | -0.408414 | 5.93074 | 0.018925 | 0.0288249 | 0.0321678 | 0.0476143 |
| wrds_equal_weight | linear_net | 3755 | 0.126826 | 0.198429 | 0.63915 | -0.408417 | 5.92527 | 0.0189262 | 0.0288251 | 0.0321678 | 0.0476145 |

_Showing first 20 of 30 rows._

## Public-vs-WRDS comparison

| route | strategy | cost_tier | sharpe | annualized_return | max_drawdown | source |
| --- | --- | --- | --- | --- | --- | --- |
| public_mvp_best_available | equal_weight | gross | 1.13269 | 0.200108 | -0.315207 | baseline_metrics_cost_tiers.csv |
| wrds_institutional_best_current | wrds_rank_lowvol_long_only | gross | 1.03559 | 0.139606 | -0.348764 | wrds_portfolio_risk |

## Acceptance summary

| gate | passed | detail |
| --- | --- | --- |
| wrds_signal_rows_positive | True | rows=688455 |
| wrds_price_rows_positive | True | rows=14433729 |
| weights_generated | True | rows=1632530 |
| weights_sum_to_one | True | max_abs_error=8.88e-16 |
| metrics_generated | True | rows=30 |
| tail_risk_present | True | VaR/ES columns present |
| public_comparison_generated | True | rows=2 |
| no_live_trading_claim | True | report explicitly states diagnostic use only |

## Interpretation reminders

- Low-volatility strength shows risk-adjusted historical evidence in this WRDS run.
- Value's higher ending wealth should be discussed alongside its larger drawdown and tail risk.
- Quality signal weakness is a research finding and should trigger sign/component/neutralization audits.
- Public MVP results can look better because public data can be less strict; WRDS is stronger institutional evidence because of PIT, CRSP/Compustat/CCM, and delisting-aware lineage.
