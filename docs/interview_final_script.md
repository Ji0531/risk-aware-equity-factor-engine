# Final Interview Script

## 30-second version

I did not just backtest factors; I built a credible research and risk engine. The project evaluates whether established equity factor ideas survive point-in-time controls, transaction costs, capacity, portfolio constraints, VaR/ES, stress testing, validation, and WRDS data-lineage checks. It is not a market-beating claim and not a live-trading claim.

## 60-second version

I built a risk-aware equity factor portfolio engine. The point was not to claim a new alpha, but to test whether known factor ideas survive the same checks an institutional research team would require: point-in-time data, WRDS CRSP/Compustat/CCM lineage, transaction costs, capacity, portfolio constraints, VaR/ES, stress testing, regime overlays, and validation. The final result is a research platform with documented limitations, not a live-trading strategy.

## 5-minute walkthrough

1. Start with the public MVP: price-based momentum, low-volatility, liquidity, baseline portfolios, costs, risk, regime overlay, and validation.
2. Extend to the WRDS institutional route: CRSP prices, Compustat fundamentals, CCM linking, filing-date-safe value/quality activation, and PIT audit.
3. Apply the portfolio/risk stack to WRDS: aggregate portfolio metrics, cost tiers, drawdown, VaR/ES, and public-vs-WRDS comparisons.
4. Package the work: dashboard pages, reports, model-validation memos, acceptance gates, GitHub releases, and recruiter-facing scripts.

## Why not claim alpha

Because the most professional conclusion is `portfolio_grade_research_platform_supported_with_limitations`. The public MVP retained weak-signal and PBO/overfitting warnings, and the WRDS route improves data lineage and universe breadth but still does not prove a deployable trading strategy.

## If asked what failed

The public MVP had weak composite IC and the validation layer retained a PBO-style warning. I kept those limitations in the final reports rather than tuning them away.

## If asked why WRDS matters

WRDS let me move from a public large-cap proxy to a CRSP/Compustat/CCM institutional route with filing-date-safe fundamentals and delisting/corporate-action-aware data handling.
