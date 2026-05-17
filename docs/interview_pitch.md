# 60-Second Interview Pitch

I built a risk-aware equity factor research engine rather than a one-off factor backtest. The project starts with public price and benchmark factor data, loads it into DuckDB, runs PIT audits, computes transparent factor signals, and evaluates IC, rank IC, spread returns, and signal turnover.

Then it moves into portfolio construction: equal-weight and rank-weight baselines, cost and capacity layers, and constrained mean-variance optimization with solver and constraint diagnostics. Every result is split into gross, linear-net, spread-net, impact-net, and capacity-adjusted tiers.

The risk layer reports drawdown, VaR/ES, factor attribution, sector exposure, stress scenarios, and risk contribution. A conservative regime overlay scales exposure during stress states; it is not used as a factor-timing alpha model. Finally, validation covers subperiods, cost sensitivity, purged CV, bootstrap uncertainty, and a PBO-style warning.

The honest conclusion is that the platform is research-supported with limitations, not a live-trading strategy. The next institutional extension is WRDS/CRSP/Compustat replication with filing-date anchored fundamentals and survivorship-free universe construction.
