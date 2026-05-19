# v1.3.0 WRDS Validation/Dashboard Integration Report

## Executive summary

The v1.3.0 extension integrates the WRDS institutional signal and portfolio/risk outputs into a dashboard-ready validation layer.

Recommended conclusion: `wrds_validation_dashboard_supported_with_limitations`.

This is not a market-beating claim and not a live-trading claim. It is a reporting, validation, and dashboard integration layer for aggregate WRDS diagnostics.

Raw WRDS rows are not included in the repository or release assets. Licensed WRDS rows are not printed, committed, or attached; only aggregate derived diagnostics are used.

## Dashboard summary

| wrds_signal_rows | wrds_n_securities | mean_value_coverage | mean_quality_coverage | portfolio_metric_rows | portfolio_acceptance_rows | portfolio_acceptance_all_passed | v1_2_release_all_passed | public_vs_wrds_portfolio_rows | best_wrds_gross_sharpe_strategy | best_wrds_gross_sharpe |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 688455 | 7786 | 0.8871858397315233 | 0.9371135419913186 | 30 | 8 | True | True | 2 | wrds_rank_lowvol_long_only | 1.0355884695529634 |

## Dashboard cards

| card | value | interpretation |
| --- | --- | --- |
| WRDS signal rows | 688455.0 | Rows in the CRSP/Compustat/CCM signal panel. |
| WRDS securities | 7786.0 | Distinct CRSP securities in the institutional route. |
| Value coverage | 0.8871858397315233 | Mean filing-date-safe value signal coverage. |
| Quality coverage | 0.9371135419913186 | Mean filing-date-safe quality signal coverage. |
| Portfolio metrics | 30.0 | Cost-tier portfolio metrics rows generated. |
| Best gross Sharpe | 1.0355884695529634 | Best gross WRDS strategy: wrds_rank_lowvol_long_only. |

## v1.2 release acceptance context

| gate | passed | detail |
| --- | --- | --- |
| portfolio_acceptance_all_passed | True | rows=8 |
| portfolio_metrics_generated | True | metric_rows=30 |
| public_vs_wrds_portfolio_comparison_generated | True | comparison_rows=2 |
| tail_risk_metrics_present | True | requires var_95 and es_95 columns in wrds_portfolio_metrics.csv |
| no_live_trading_claim | True | report must explicitly reject live-trading claims |
| no_wrds_raw_rows_in_release | True | release docs must say raw WRDS rows are not included |

## WRDS portfolio acceptance

| gate | passed | detail |
| --- | --- | --- |
| wrds_signal_rows_positive | True | rows=688455 |
| wrds_price_rows_positive | True | rows=14433729 |
| weights_generated | True | rows=1632528 |
| weights_sum_to_one | True | max_abs_error=8.88e-16 |
| metrics_generated | True | rows=30 |
| tail_risk_present | True | VaR/ES columns present |
| public_comparison_generated | True | rows=2 |
| no_live_trading_claim | True | report explicitly states diagnostic use only |

## Public-vs-WRDS portfolio comparison

| route | strategy | cost_tier | sharpe | annualized_return | max_drawdown | source |
| --- | --- | --- | --- | --- | --- | --- |
| public_mvp_best_available | equal_weight | gross | 1.1326852721571783 | 0.2001079673669827 | -0.3152065669046947 | baseline_metrics_cost_tiers.csv |
| wrds_institutional_best_current | wrds_rank_lowvol_long_only | gross | 1.0355884695529634 | 0.1396063178951141 | -0.3487637436139505 | wrds_portfolio_risk |

## First WRDS portfolio metric rows

| strategy | cost_tier | n_days | annualized_return | annualized_volatility | sharpe | max_drawdown | ending_wealth | var_95 | es_95 | var_99 | es_99 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| wrds_equal_weight | capacity_adjusted | 3755 | 0.1261626932677055 | 0.198417696370067 | 0.6358439573474369 | -0.4084436768549229 | 5.873512309080629 | 0.0189374546308489 | 0.0288273222278239 | 0.0321677708256659 | 0.0476162548420815 |
| wrds_equal_weight | gross | 3755 | 0.1268957861843311 | 0.1984305006853494 | 0.6394973844547689 | -0.4084137679243225 | 5.9307432882905475 | 0.0189250261709113 | 0.0288248662635735 | 0.0321677708256659 | 0.0476143392715296 |
| wrds_equal_weight | impact_net | 3755 | 0.1265117926610228 | 0.198423489476745 | 0.6375847587130045 | -0.4084294346004777 | 5.9007011812066175 | 0.0189315363165929 | 0.028826152721038 | 0.0321677708256659 | 0.0476153426656283 |
| wrds_equal_weight | linear_net | 3755 | 0.1268259704001506 | 0.1984291761471651 | 0.6391498108427868 | -0.4084166164261897 | 5.925270591437276 | 0.0189262098337625 | 0.0288251001649307 | 0.0321677708256659 | 0.0476145217068203 |
| wrds_equal_weight | spread_net | 3755 | 0.1267212457102766 | 0.1984272308165686 | 0.6386283031254975 | -0.4084208891662457 | 5.91707029955438 | 0.0189279853280393 | 0.0288254510169664 | 0.0321677708256659 | 0.0476147953597563 |
| wrds_rank_composite_long_only | capacity_adjusted | 3692 | 0.1244789780880524 | 0.1863848064959358 | 0.6678601138594775 | -0.4065332609411708 | 5.577988059563188 | 0.0176982327595265 | 0.0273807131036127 | 0.0310156698093055 | 0.0459347106108091 |
| wrds_rank_composite_long_only | gross | 3692 | 0.1404555593329235 | 0.1863731342854217 | 0.7536255687894503 | -0.3944518527147144 | 6.858724693005022 | 0.0176848459904262 | 0.027261299833673 | 0.0306380174793341 | 0.0458238105529148 |
| wrds_rank_composite_long_only | impact_net | 3692 | 0.1320612522310038 | 0.1863680018875845 | 0.7086047545364679 | -0.4008089458922379 | 6.155129102377424 | 0.0176982327595265 | 0.0273222584704319 | 0.0306771978011575 | 0.0458631045621449 |
| wrds_rank_composite_long_only | linear_net | 3692 | 0.1389251143120289 | 0.1863703607725197 | 0.7454249363266426 | -0.3956124157422943 | 6.725105049273624 | 0.0176848459904262 | 0.0272722131222052 | 0.0306380174793341 | 0.0458309549182294 |
| wrds_rank_composite_long_only | spread_net | 3692 | 0.1366329568020203 | 0.1863677340947491 | 0.7331363310590894 | -0.3973493136126652 | 6.529511967177977 | 0.0176848459904262 | 0.0272885830550034 | 0.0306380174793341 | 0.0458416714662012 |
| wrds_rank_lowvol_long_only | capacity_adjusted | 3629 | 0.1321546610321671 | 0.1348457872687469 | 0.9800429342948888 | -0.3491268376557307 | 5.974281884773333 | 0.0113966597268905 | 0.0197521481789213 | 0.0222969107087467 | 0.0370855402717891 |
| wrds_rank_lowvol_long_only | gross | 3629 | 0.1396063178951141 | 0.1348086831783464 | 1.0355884695529634 | -0.3487637436139505 | 6.566211367555594 | 0.0113407010545756 | 0.0196954923884809 | 0.022252376626193 | 0.0369685963131085 |
| wrds_rank_lowvol_long_only | impact_net | 3629 | 0.135697586549957 | 0.1348242854955443 | 1.0064773275170933 | -0.3489539357310731 | 6.249233909671547 | 0.0113941943762198 | 0.0197239624132206 | 0.0222969107087467 | 0.0370298526724174 |
| wrds_rank_lowvol_long_only | linear_net | 3629 | 0.1388947408922956 | 0.1348108925752633 | 1.0302931628076888 | -0.3487983239988821 | 6.507414763397049 | 0.0113407010545756 | 0.0197006094585037 | 0.0222969107087467 | 0.0369797338329829 |
| wrds_rank_lowvol_long_only | spread_net | 3629 | 0.1378281245805366 | 0.1348147295253773 | 1.022352120319257 | -0.3488501945762794 | 6.4201987399559695 | 0.0113456732098142 | 0.019708285063538 | 0.0222969107087467 | 0.0369964401127944 |
| wrds_rank_momentum_long_only | capacity_adjusted | 3522 | 0.1199101659116335 | 0.2196253256223782 | 0.5459760415691127 | -0.4238778289486837 | 4.868482227591372 | 0.0217608576720009 | 0.0325663954147844 | 0.0356560556299351 | 0.0543371305987561 |
| wrds_rank_momentum_long_only | gross | 3522 | 0.1370464645976077 | 0.2196402236997224 | 0.6239588645883397 | -0.4183393316289415 | 6.019590081558313 | 0.0217527733186685 | 0.0324750439444025 | 0.03550698362518 | 0.0542588491720966 |
| wrds_rank_momentum_long_only | impact_net | 3522 | 0.128040612533629 | 0.2196218076993689 | 0.5830050024399149 | -0.4186946392118762 | 5.386423211315028 | 0.0217527733186685 | 0.0325217943257879 | 0.03550698362518 | 0.0542972005536255 |
| wrds_rank_momentum_long_only | linear_net | 3522 | 0.1354041591614998 | 0.2196351389512942 | 0.6164958840740267 | -0.4184039330076565 | 5.899206845736648 | 0.0217527733186685 | 0.0324835440137453 | 0.03550698362518 | 0.0542658221505564 |
| wrds_rank_momentum_long_only | spread_net | 3522 | 0.1329447707114317 | 0.219628958742118 | 0.6053153075662104 | -0.4185008350757303 | 5.723104350454353 | 0.0217527733186685 | 0.0324962941177595 | 0.03550698362518 | 0.0542762816182461 |
| wrds_rank_quality_long_only | capacity_adjusted | 3736 | 0.1218225829448353 | 0.2002853204546454 | 0.60824519075237 | -0.4759756604318685 | 5.497253385630328 | 0.0198028168164395 | 0.0294378316911344 | 0.0323887576745825 | 0.046658193565995 |
| wrds_rank_quality_long_only | gross | 3736 | 0.1339174849596893 | 0.2002337347375713 | 0.6688058090471278 | -0.4635709461719853 | 6.444536495016051 | 0.0198028168164395 | 0.0293596365031869 | 0.0323887576745825 | 0.0465637641798909 |
| wrds_rank_quality_long_only | impact_net | 3736 | 0.1275681467275267 | 0.2002510407854065 | 0.6370411171257361 | -0.4691044386768713 | 5.929767741599217 | 0.0198028168164395 | 0.0294005958873499 | 0.0323887576745825 | 0.0466132271916597 |
| wrds_rank_quality_long_only | linear_net | 3736 | 0.132760777639602 | 0.2002352912403074 | 0.6630238696547874 | -0.4642469115978986 | 6.347757719669147 | 0.0198028168164395 | 0.0293670836639438 | 0.0323887576745825 | 0.046572757454758 |
| wrds_rank_quality_long_only | spread_net | 3736 | 0.1310276199190969 | 0.2002389510927087 | 0.6543563038263839 | -0.4652594278127949 | 6.205282628601484 | 0.0198028168164395 | 0.0293782544050791 | 0.0323887576745825 | 0.0465862473670586 |
| wrds_rank_value_long_only | capacity_adjusted | 3736 | 0.1855903519233082 | 0.2141618094454222 | 0.8665893905355928 | -0.4782829246700798 | 12.477012813802803 | 0.0193292846997269 | 0.029578552918765 | 0.0317198518813362 | 0.0505690956493699 |
| wrds_rank_value_long_only | gross | 3736 | 0.1944902371318351 | 0.2141848860254858 | 0.9080483723239592 | -0.4724524097293814 | 13.939998908941789 | 0.0192963384690546 | 0.0295221338247808 | 0.0317198518813362 | 0.0505079593325058 |
| wrds_rank_value_long_only | impact_net | 3736 | 0.1898212025780337 | 0.2141685529163466 | 0.8863168751584977 | -0.4755141555556839 | 13.153647872874348 | 0.0192963384690546 | 0.0295516866835344 | 0.0317198518813362 | 0.0505399831175299 |
| wrds_rank_value_long_only | linear_net | 3736 | 0.1936401431388441 | 0.2141812217485034 | 0.9040948667583046 | -0.473010349096665 | 13.793640361811155 | 0.0192963384690546 | 0.0295275070718269 | 0.0317198518813362 | 0.0505137818388738 |
| wrds_rank_value_long_only | spread_net | 3736 | 0.1923659848820946 | 0.2141763041583462 | 0.8981665158432904 | -0.4738462085616224 | 13.576953127128691 | 0.0192963384690546 | 0.0295355669423961 | 0.0317198518813362 | 0.0505225155984258 |

## Required limitations

- This is not a market-beating claim.
- This is not a live-trading claim.
- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS data remain local-only; release assets contain only aggregate diagnostics.
- Portfolio/risk results should be interpreted as model-risk-aware research diagnostics, not investment advice.
