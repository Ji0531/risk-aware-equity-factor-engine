# v1.2.0 WRDS Portfolio/Risk Extension Report

## Executive summary

The v1.2.0 extension applies the portfolio, cost, and risk reporting discipline to the WRDS institutional signal panel created in v1.1.0.

Recommended conclusion: `wrds_portfolio_risk_supported_with_limitations`.

This is not a market-beating claim and not a live-trading claim. It is an institutional research-platform extension that evaluates aggregate portfolio/risk behavior using PIT WRDS signals.

Licensed WRDS raw rows are not printed, committed, or attached to the release. Raw WRDS rows are not included in the repository or release assets. This report uses only aggregate derived diagnostics.

## v1.2.0 release acceptance

| gate | passed | detail |
| --- | --- | --- |
| portfolio_acceptance_all_passed | True | rows=8 |
| portfolio_metrics_generated | True | metric_rows=30 |
| public_vs_wrds_portfolio_comparison_generated | True | comparison_rows=2 |
| tail_risk_metrics_present | True | requires var_95 and es_95 columns in wrds_portfolio_metrics.csv |
| no_live_trading_claim | True | report must explicitly reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs must say raw WRDS rows are not included |

Overall v1.2 gate: `True`.

## WRDS portfolio metrics

| strategy | cost_tier | n_days | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | var_95 | es_95 | var_99 | es_99 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wrds_equal_weight | capacity_adjusted | 3755 | 0.126163 | 0.198418 | 0.635844 | -0.408444 | 5.87351 | 0.0189375 | 0.0288273 | 0.0321678 | 0.0476163 |
| wrds_equal_weight | gross | 3755 | 0.126896 | 0.198431 | 0.639497 | -0.408414 | 5.93074 | 0.018925 | 0.0288249 | 0.0321678 | 0.0476143 |
| wrds_equal_weight | impact_net | 3755 | 0.126512 | 0.198423 | 0.637585 | -0.408429 | 5.9007 | 0.0189315 | 0.0288262 | 0.0321678 | 0.0476153 |
| wrds_equal_weight | linear_net | 3755 | 0.126826 | 0.198429 | 0.63915 | -0.408417 | 5.92527 | 0.0189262 | 0.0288251 | 0.0321678 | 0.0476145 |
| wrds_equal_weight | spread_net | 3755 | 0.126721 | 0.198427 | 0.638628 | -0.408421 | 5.91707 | 0.018928 | 0.0288255 | 0.0321678 | 0.0476148 |
| wrds_rank_composite_long_only | capacity_adjusted | 3692 | 0.124479 | 0.186385 | 0.66786 | -0.406533 | 5.57799 | 0.0176982 | 0.0273807 | 0.0310157 | 0.0459347 |
| wrds_rank_composite_long_only | gross | 3692 | 0.140456 | 0.186373 | 0.753626 | -0.394452 | 6.85872 | 0.0176848 | 0.0272613 | 0.030638 | 0.0458238 |
| wrds_rank_composite_long_only | impact_net | 3692 | 0.132061 | 0.186368 | 0.708605 | -0.400809 | 6.15513 | 0.0176982 | 0.0273223 | 0.0306772 | 0.0458631 |
| wrds_rank_composite_long_only | linear_net | 3692 | 0.138925 | 0.18637 | 0.745425 | -0.395612 | 6.72511 | 0.0176848 | 0.0272722 | 0.030638 | 0.045831 |
| wrds_rank_composite_long_only | spread_net | 3692 | 0.136633 | 0.186368 | 0.733136 | -0.397349 | 6.52951 | 0.0176848 | 0.0272886 | 0.030638 | 0.0458417 |
| wrds_rank_lowvol_long_only | capacity_adjusted | 3629 | 0.132155 | 0.134846 | 0.980043 | -0.349127 | 5.97428 | 0.0113967 | 0.0197521 | 0.0222969 | 0.0370855 |
| wrds_rank_lowvol_long_only | gross | 3629 | 0.139606 | 0.134809 | 1.03559 | -0.348764 | 6.56621 | 0.0113407 | 0.0196955 | 0.0222524 | 0.0369686 |
| wrds_rank_lowvol_long_only | impact_net | 3629 | 0.135698 | 0.134824 | 1.00648 | -0.348954 | 6.24923 | 0.0113942 | 0.019724 | 0.0222969 | 0.0370299 |
| wrds_rank_lowvol_long_only | linear_net | 3629 | 0.138895 | 0.134811 | 1.03029 | -0.348798 | 6.50741 | 0.0113407 | 0.0197006 | 0.0222969 | 0.0369797 |
| wrds_rank_lowvol_long_only | spread_net | 3629 | 0.137828 | 0.134815 | 1.02235 | -0.34885 | 6.4202 | 0.0113457 | 0.0197083 | 0.0222969 | 0.0369964 |
| wrds_rank_momentum_long_only | capacity_adjusted | 3522 | 0.11991 | 0.219625 | 0.545976 | -0.423878 | 4.86848 | 0.0217609 | 0.0325664 | 0.0356561 | 0.0543371 |
| wrds_rank_momentum_long_only | gross | 3522 | 0.137046 | 0.21964 | 0.623959 | -0.418339 | 6.01959 | 0.0217528 | 0.032475 | 0.035507 | 0.0542588 |
| wrds_rank_momentum_long_only | impact_net | 3522 | 0.128041 | 0.219622 | 0.583005 | -0.418695 | 5.38642 | 0.0217528 | 0.0325218 | 0.035507 | 0.0542972 |
| wrds_rank_momentum_long_only | linear_net | 3522 | 0.135404 | 0.219635 | 0.616496 | -0.418404 | 5.89921 | 0.0217528 | 0.0324835 | 0.035507 | 0.0542658 |
| wrds_rank_momentum_long_only | spread_net | 3522 | 0.132945 | 0.219629 | 0.605315 | -0.418501 | 5.7231 | 0.0217528 | 0.0324963 | 0.035507 | 0.0542763 |
| wrds_rank_quality_long_only | capacity_adjusted | 3736 | 0.121823 | 0.200285 | 0.608245 | -0.475976 | 5.49725 | 0.0198028 | 0.0294378 | 0.0323888 | 0.0466582 |
| wrds_rank_quality_long_only | gross | 3736 | 0.133917 | 0.200234 | 0.668806 | -0.463571 | 6.44454 | 0.0198028 | 0.0293596 | 0.0323888 | 0.0465638 |
| wrds_rank_quality_long_only | impact_net | 3736 | 0.127568 | 0.200251 | 0.637041 | -0.469104 | 5.92977 | 0.0198028 | 0.0294006 | 0.0323888 | 0.0466132 |
| wrds_rank_quality_long_only | linear_net | 3736 | 0.132761 | 0.200235 | 0.663024 | -0.464247 | 6.34776 | 0.0198028 | 0.0293671 | 0.0323888 | 0.0465728 |
| wrds_rank_quality_long_only | spread_net | 3736 | 0.131028 | 0.200239 | 0.654356 | -0.465259 | 6.20528 | 0.0198028 | 0.0293783 | 0.0323888 | 0.0465862 |
| wrds_rank_value_long_only | capacity_adjusted | 3736 | 0.18559 | 0.214162 | 0.866589 | -0.478283 | 12.477 | 0.0193293 | 0.0295786 | 0.0317199 | 0.0505691 |
| wrds_rank_value_long_only | gross | 3736 | 0.19449 | 0.214185 | 0.908048 | -0.472452 | 13.94 | 0.0192963 | 0.0295221 | 0.0317199 | 0.050508 |
| wrds_rank_value_long_only | impact_net | 3736 | 0.189821 | 0.214169 | 0.886317 | -0.475514 | 13.1536 | 0.0192963 | 0.0295517 | 0.0317199 | 0.05054 |
| wrds_rank_value_long_only | linear_net | 3736 | 0.19364 | 0.214181 | 0.904095 | -0.47301 | 13.7936 | 0.0192963 | 0.0295275 | 0.0317199 | 0.0505138 |
| wrds_rank_value_long_only | spread_net | 3736 | 0.192366 | 0.214176 | 0.898167 | -0.473846 | 13.577 | 0.0192963 | 0.0295356 | 0.0317199 | 0.0505225 |

## Public MVP vs WRDS portfolio comparison

| route | strategy | cost_tier | sharpe | annualized_return | max_drawdown | source |
| --- | --- | --- | --- | --- | --- | --- |
| public_mvp_best_available | equal_weight | gross | 1.13269 | 0.200108 | -0.315207 | baseline_metrics_cost_tiers.csv |
| wrds_institutional_best_current | wrds_rank_lowvol_long_only | gross | 1.03559 | 0.139606 | -0.348764 | wrds_portfolio_risk |

## WRDS rebalance diagnostics sample

| strategy | rebalance_date | n_names | n_weighted | weight_sum | weight_sum_abs_error | max_weight | one_way_turnover |
| --- | --- | --- | --- | --- | --- | --- | --- |
| wrds_equal_weight | 2010-01-29 | 4067 | 4067 | 1 | 4.44089e-16 | 0.000245881 | 0.5 |
| wrds_rank_composite_long_only | 2010-01-29 | 4067 | 0 | 0 |  |  |  |
| wrds_rank_value_long_only | 2010-01-29 | 4067 | 0 | 0 |  |  |  |
| wrds_rank_quality_long_only | 2010-01-29 | 4067 | 0 | 0 |  |  |  |
| wrds_rank_momentum_long_only | 2010-01-29 | 4067 | 0 | 0 |  |  |  |
| wrds_rank_lowvol_long_only | 2010-01-29 | 4067 | 0 | 0 |  |  |  |
| wrds_equal_weight | 2010-02-26 | 4054 | 4054 | 1 | 0 | 0.00024667 | 0.00639292 |
| wrds_rank_composite_long_only | 2010-02-26 | 4054 | 0 | 0 |  |  |  |
| wrds_rank_value_long_only | 2010-02-26 | 4054 | 24 | 1 | 0 | 0.0416667 | 0.5 |
| wrds_rank_quality_long_only | 2010-02-26 | 4054 | 24 | 1 | 0 | 0.0416667 | 0.5 |
| wrds_rank_momentum_long_only | 2010-02-26 | 4054 | 0 | 0 |  |  |  |
| wrds_rank_lowvol_long_only | 2010-02-26 | 4054 | 0 | 0 |  |  |  |
| wrds_equal_weight | 2010-03-31 | 4043 | 4043 | 1 | 0 | 0.000247341 | 0.00666009 |
| wrds_rank_composite_long_only | 2010-03-31 | 4043 | 0 | 0 |  |  |  |
| wrds_rank_value_long_only | 2010-03-31 | 4043 | 95 | 1 | 2.22045e-16 | 0.02 | 0.81011 |
| wrds_rank_quality_long_only | 2010-03-31 | 4043 | 98 | 1 | 0 | 0.02 | 0.847835 |
| wrds_rank_momentum_long_only | 2010-03-31 | 4043 | 0 | 0 |  |  |  |
| wrds_rank_lowvol_long_only | 2010-03-31 | 4043 | 0 | 0 |  |  |  |
| wrds_equal_weight | 2010-04-30 | 4033 | 4033 | 1 | 0 | 0.000247954 | 0.00667821 |
| wrds_rank_composite_long_only | 2010-04-30 | 4033 | 579 | 1 | 0 | 0.00344828 | 0.5 |
| wrds_rank_value_long_only | 2010-04-30 | 4033 | 583 | 1 | 0 | 0.00342466 | 0.89813 |
| wrds_rank_quality_long_only | 2010-04-30 | 4033 | 595 | 1 | 0 | 0.0033557 | 0.769507 |
| wrds_rank_momentum_long_only | 2010-04-30 | 4033 | 0 | 0 |  |  |  |
| wrds_rank_lowvol_long_only | 2010-04-30 | 4033 | 0 | 0 |  |  |  |
| wrds_equal_weight | 2010-05-28 | 4032 | 4032 | 1 | 0 | 0.000248016 | 0.00471113 |
| wrds_rank_composite_long_only | 2010-05-28 | 4032 | 1096 | 1 | 0 | 0.00182315 | 0.549898 |
| wrds_rank_value_long_only | 2010-05-28 | 4032 | 1108 | 1 | 0 | 0.00180343 | 0.55686 |
| wrds_rank_quality_long_only | 2010-05-28 | 4032 | 1152 | 1 | 0 | 0.00173461 | 0.515554 |
| wrds_rank_momentum_long_only | 2010-05-28 | 4032 | 0 | 0 |  |  |  |
| wrds_rank_lowvol_long_only | 2010-05-28 | 4032 | 0 | 0 |  |  |  |

_Showing first 30 of 1080 rows._

## WRDS value/quality coverage context

| signal_date | n_names | n_value | n_quality | pct_value | pct_quality | n_composite |
| --- | --- | --- | --- | --- | --- | --- |
| 2010-01-29 | 4067 | 0 | 0 | 0 | 0 | 0 |
| 2010-02-26 | 4054 | 79 | 80 | 0.0194869 | 0.0197336 | 0 |
| 2010-03-31 | 4043 | 316 | 326 | 0.0781598 | 0.0806332 | 0 |
| 2010-04-30 | 4033 | 1943 | 1982 | 0.481775 | 0.491446 | 1928 |
| 2010-05-28 | 4032 | 3692 | 3840 | 0.915675 | 0.952381 | 3653 |
| 2010-06-30 | 4033 | 3748 | 3896 | 0.929333 | 0.96603 | 3718 |
| 2010-07-30 | 4007 | 3729 | 3866 | 0.930621 | 0.964812 | 3870 |
| 2010-08-31 | 4002 | 3749 | 3891 | 0.936782 | 0.972264 | 3886 |
| 2010-09-30 | 3990 | 3740 | 3883 | 0.937343 | 0.973183 | 3888 |
| 2010-10-29 | 3974 | 3724 | 3851 | 0.937091 | 0.969049 | 3862 |
| 2010-11-30 | 3961 | 3727 | 3849 | 0.940924 | 0.971724 | 3858 |
| 2010-12-31 | 3942 | 3698 | 3817 | 0.938102 | 0.96829 | 3886 |
| 2011-01-31 | 3930 | 3680 | 3800 | 0.936387 | 0.966921 | 3865 |
| 2011-02-28 | 3928 | 3685 | 3806 | 0.938136 | 0.968941 | 3860 |
| 2011-03-31 | 3912 | 3656 | 3806 | 0.93456 | 0.972904 | 3865 |
| 2011-04-29 | 3887 | 3633 | 3775 | 0.934654 | 0.971186 | 3832 |
| 2011-05-31 | 3877 | 3666 | 3779 | 0.945576 | 0.974723 | 3836 |
| 2011-06-30 | 3849 | 3629 | 3741 | 0.942842 | 0.971941 | 3805 |
| 2011-07-29 | 3844 | 3612 | 3720 | 0.939646 | 0.967742 | 3781 |
| 2011-08-31 | 3837 | 3636 | 3754 | 0.947615 | 0.978369 | 3792 |

_Showing first 20 of 180 rows._

## Interpretation discipline

- A higher or lower WRDS portfolio result versus the public MVP should not be framed as proof of alpha.
- The WRDS route is stronger evidence of institutional data engineering because it uses CRSP, Compustat, CCM links, filing-date-safe fundamentals, and PIT audits.
- Any weak value/quality or portfolio result remains useful if it is documented as a limitation or failed experiment.
