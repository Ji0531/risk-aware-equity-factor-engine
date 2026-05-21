# Final WRDS Experiment Synthesis

This report uses aggregate experiment-registry metrics only.
It does not contain raw WRDS licensed rows.

## Registry status

- Registry rows: `635`
- Experiments: `21`
- Acceptance values: `['8/8']`

## Decision matrix

| category | winner_or_status | evidence | caveat |
| --- | --- | --- | --- |
| Best full-period single-factor Sharpe | wrds_rank_lowvol_long_only | Sharpe=1.036, return=0.140, DD=-0.349 | Historical WRDS diagnostic. |
| Best full-period composite by Sharpe | lowvol_value | Sharpe=0.914, return=0.150, DD=-0.407 | Compare with return/wealth objectives; Sharpe is not the only objective. |
| Best full-period composite by return | profitability_only | Return=0.163, Sharpe=0.869, DD=-0.421 | Higher return may come with higher volatility/drawdown. |
| Best full-period quality replacement | profitability_only | Quality-only Sharpe=0.884, return=0.177, DD=-0.409 | Still needs sector/size-neutral checks before stronger claims. |
| Best composite by subperiod | 2010_2014: lowvol_value, 2015_2019: lowvol_value, 2020_2024: profitability_only | Subperiod winners selected by gross Sharpe. | Different regimes prefer different composites. |
| Best quality variant by subperiod | 2010_2014: profitability_only, 2015_2019: profitability_only, 2020_2024: profitability_only | Quality/profitability variants selected by gross Sharpe. | Validate with neutralization and cost sensitivity. |

## Full-period composite comparison

| experiment | strategy | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lowvol_value | wrds_rank_composite_long_only | 0.150432 | 0.164659 | 0.913601 | -0.406766 | 7.98527 | 8/8 |
| no_quality | wrds_rank_composite_long_only | 0.151662 | 0.171366 | 0.885021 | -0.410459 | 8.11277 | 8/8 |
| profitability_only | wrds_rank_composite_long_only | 0.162877 | 0.187356 | 0.869342 | -0.420914 | 9.36619 | 8/8 |
| quality_no_leverage | wrds_rank_composite_long_only | 0.158924 | 0.187363 | 0.848216 | -0.428311 | 8.90514 | 8/8 |
| quality_flip | wrds_rank_composite_long_only | 0.152701 | 0.187642 | 0.813789 | -0.431611 | 8.22198 | 8/8 |
| base | wrds_rank_composite_long_only | 0.140389 | 0.186363 | 0.753309 | -0.394414 | 6.85287 | 8/8 |

## Full-period quality/profitability comparison

| experiment | strategy | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| profitability_only | wrds_rank_quality_long_only | 0.176546 | 0.199687 | 0.884113 | -0.40861 | 11.138 | 8/8 |
| quality_no_leverage | wrds_rank_quality_long_only | 0.157084 | 0.203965 | 0.770151 | -0.41026 | 8.6978 | 8/8 |
| base | wrds_rank_quality_long_only | 0.133917 | 0.200234 | 0.668804 | -0.463611 | 6.44452 | 8/8 |
| lowvol_value | wrds_rank_quality_long_only | 0.133917 | 0.200234 | 0.668804 | -0.463611 | 6.44452 | 8/8 |
| no_quality | wrds_rank_quality_long_only | 0.133917 | 0.200234 | 0.668804 | -0.463611 | 6.44452 | 8/8 |
| quality_flip | wrds_rank_quality_long_only | 0.113872 | 0.206876 | 0.550437 | -0.481162 | 4.94713 | 8/8 |

## Subperiod best strategy

| experiment | strategy | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2010_2014 | wrds_rank_value_long_only | 0.247371 | 0.150844 | 1.63991 | -0.265446 | 2.91568 | 8/8 |
| 2015_2019 | wrds_rank_lowvol_long_only | 0.138993 | 0.103683 | 1.34056 | -0.171997 | 1.89527 | 8/8 |
| 2020_2024 | wrds_rank_value_long_only | 0.234047 | 0.298115 | 0.785089 | -0.435672 | 2.80752 | 8/8 |

## Subperiod composite comparison

| period | variant | experiment | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010_2014 | lowvol_value | lowvol_value_2010_2014 | 0.213759 | 0.156611 | 1.3649 | -0.209375 | 2.55451 | 8/8 |
| 2010_2014 | profitability_only | profitability_only_2010_2014 | 0.227889 | 0.183206 | 1.24389 | -0.257589 | 2.70173 | 8/8 |
| 2010_2014 | quality_no_leverage | quality_no_leverage_2010_2014 | 0.224668 | 0.182014 | 1.23434 | -0.253149 | 2.6676 | 8/8 |
| 2010_2014 | base | 2010_2014 | 0.178203 | 0.184921 | 0.963672 | -0.256184 | 2.14962 | 8/8 |
| 2015_2019 | lowvol_value | lowvol_value_2015_2019 | 0.12264 | 0.119032 | 1.03031 | -0.209958 | 1.76529 | 8/8 |
| 2015_2019 | profitability_only | profitability_only_2015_2019 | 0.101144 | 0.137801 | 0.733988 | -0.251811 | 1.60534 | 8/8 |
| 2015_2019 | quality_no_leverage | quality_no_leverage_2015_2019 | 0.0981058 | 0.137479 | 0.713606 | -0.253707 | 1.5837 | 8/8 |
| 2015_2019 | base | 2015_2019 | 0.095002 | 0.137894 | 0.688949 | -0.251387 | 1.56183 | 8/8 |
| 2020_2024 | profitability_only | profitability_only_2020_2024 | 0.179597 | 0.230897 | 0.777822 | -0.418569 | 2.24968 | 8/8 |
| 2020_2024 | quality_no_leverage | quality_no_leverage_2020_2024 | 0.1746 | 0.232 | 0.752587 | -0.420149 | 2.20329 | 8/8 |
| 2020_2024 | base | 2020_2024 | 0.164171 | 0.227124 | 0.722827 | -0.387616 | 2.10892 | 8/8 |
| 2020_2024 | lowvol_value | lowvol_value_2020_2024 | 0.136226 | 0.20741 | 0.656798 | -0.406701 | 1.87181 | 8/8 |

## Subperiod quality/profitability comparison

| period | variant | experiment | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2010_2014 | profitability_only | profitability_only_2010_2014 | 0.228622 | 0.180006 | 1.27008 | -0.243361 | 2.70955 | 8/8 |
| 2010_2014 | quality_no_leverage | quality_no_leverage_2010_2014 | 0.212282 | 0.181265 | 1.17112 | -0.247486 | 2.5395 | 8/8 |
| 2010_2014 | base_quality | 2010_2014 | 0.181704 | 0.180875 | 1.00458 | -0.249874 | 2.24406 | 8/8 |
| 2015_2019 | profitability_only | profitability_only_2015_2019 | 0.136541 | 0.141955 | 0.961866 | -0.242069 | 1.87531 | 8/8 |
| 2015_2019 | base_quality | 2015_2019 | 0.119449 | 0.141749 | 0.842679 | -0.245044 | 1.74078 | 8/8 |
| 2015_2019 | quality_no_leverage | quality_no_leverage_2015_2019 | 0.122208 | 0.145175 | 0.841798 | -0.250778 | 1.76196 | 8/8 |
| 2020_2024 | profitability_only | profitability_only_2020_2024 | 0.184961 | 0.260092 | 0.711137 | -0.404542 | 2.30035 | 8/8 |
| 2020_2024 | quality_no_leverage | quality_no_leverage_2020_2024 | 0.156265 | 0.267266 | 0.584682 | -0.402516 | 2.03954 | 8/8 |
| 2020_2024 | base_quality | 2020_2024 | 0.114393 | 0.261104 | 0.438113 | -0.463611 | 1.70176 | 8/8 |

## Top rows by Sharpe

| experiment | strategy | cost_tier | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | acceptance_passed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lowvol_value_2010_2014 | wrds_rank_value_long_only | gross | 0.247371 | 0.150844 | 1.63991 | -0.265446 | 2.91568 | 8/8 |
| profitability_only_2010_2014 | wrds_rank_value_long_only | gross | 0.247371 | 0.150844 | 1.63991 | -0.265446 | 2.91568 | 8/8 |
| 2010_2014 | wrds_rank_value_long_only | gross | 0.247371 | 0.150844 | 1.63991 | -0.265446 | 2.91568 | 8/8 |
| quality_no_leverage_2010_2014 | wrds_rank_value_long_only | gross | 0.247371 | 0.150844 | 1.63991 | -0.265446 | 2.91568 | 8/8 |
| quality_no_leverage_2010_2014 | wrds_rank_lowvol_long_only | gross | 0.203541 | 0.128239 | 1.58721 | -0.162764 | 2.26657 | 8/8 |
| 2010_2014 | wrds_rank_lowvol_long_only | gross | 0.203541 | 0.128239 | 1.58721 | -0.162764 | 2.26657 | 8/8 |
| profitability_only_2010_2014 | wrds_rank_lowvol_long_only | gross | 0.203541 | 0.128239 | 1.58721 | -0.162764 | 2.26657 | 8/8 |
| lowvol_value_2010_2014 | wrds_rank_lowvol_long_only | gross | 0.203541 | 0.128239 | 1.58721 | -0.162764 | 2.26657 | 8/8 |
| lowvol_value_2010_2014 | wrds_rank_composite_long_only | gross | 0.213759 | 0.156611 | 1.3649 | -0.209375 | 2.55451 | 8/8 |
| profitability_only_2015_2019 | wrds_rank_lowvol_long_only | gross | 0.138993 | 0.103683 | 1.34056 | -0.171997 | 1.89527 | 8/8 |
| lowvol_value_2015_2019 | wrds_rank_lowvol_long_only | gross | 0.138993 | 0.103683 | 1.34056 | -0.171997 | 1.89527 | 8/8 |
| 2015_2019 | wrds_rank_lowvol_long_only | gross | 0.138993 | 0.103683 | 1.34056 | -0.171997 | 1.89527 | 8/8 |
| quality_no_leverage_2015_2019 | wrds_rank_lowvol_long_only | gross | 0.138993 | 0.103683 | 1.34056 | -0.171997 | 1.89527 | 8/8 |
| profitability_only_2010_2014 | wrds_rank_quality_long_only | gross | 0.228622 | 0.180006 | 1.27008 | -0.243361 | 2.70955 | 8/8 |
| top10 | wrds_rank_lowvol_long_only | gross | 0.130394 | 0.103529 | 1.2595 | -0.283398 | 5.84189 | 8/8 |
| profitability_only_2010_2014 | wrds_rank_composite_long_only | gross | 0.227889 | 0.183206 | 1.24389 | -0.257589 | 2.70173 | 8/8 |
| quality_no_leverage_2010_2014 | wrds_rank_composite_long_only | gross | 0.224668 | 0.182014 | 1.23434 | -0.253149 | 2.6676 | 8/8 |
| quality_no_leverage_2010_2014 | wrds_rank_quality_long_only | gross | 0.212282 | 0.181265 | 1.17112 | -0.247486 | 2.5395 | 8/8 |
| profitability_only_2010_2014 | wrds_equal_weight | gross | 0.193419 | 0.17928 | 1.07887 | -0.272608 | 2.38543 | 8/8 |
| 2010_2014 | wrds_equal_weight | gross | 0.193419 | 0.17928 | 1.07887 | -0.272608 | 2.38543 | 8/8 |

## Interpretation summary

- Low-vol remains the strongest full-period single-factor Sharpe signal.
- Value remains the strongest absolute-return/ending-wealth factor, with larger drawdown.
- Original quality was weak because the leverage penalty worked against the observed IC direction.
- Profitability-only is the strongest quality replacement in the tested full-period and subperiod diagnostics.
- Lowvol-value is the best full-period composite by Sharpe, especially strong in 2010–2019.
- Profitability-only composite is stronger in the 2020–2024 regime than lowvol-value, but with drawdown caveats.
- Results are historical research diagnostics based on aggregate outputs.
