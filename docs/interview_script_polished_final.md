# Final Interview Script

## 60-second pitch

I did not just backtest factors; I built a credible research and risk engine. The project starts with a public MVP, then extends into a WRDS institutional route using CRSP prices, Compustat fundamentals, and CCM links. The engine builds factor signals, enforces point-in-time controls, applies transaction cost and capacity tiers, constructs portfolios, reports VaR/ES and stress tests, and runs validation diagnostics including purged CV, bootstrap uncertainty, and a PBO-style overfitting proxy.

The final conclusion is `portfolio_grade_research_platform_supported_with_limitations`. This is not a market-beating claim and not a live-trading claim. Its value is that every stage produces acceptance gates, failure cases, risk diagnostics, and release-ready artifacts that a Quant Research, Systematic Equity, Portfolio Analyst, Market Risk, or Quant Developer team can inspect.

## 5-minute walkthrough

1. **Problem framing:** Alpha is cheap; credible implementation is scarce.
2. **Data discipline:** Public MVP first, then WRDS CRSP/Compustat/CCM with PIT audit.
3. **Signal layer:** Momentum, low-volatility, liquidity, value, and quality with winsorization, z-scoring, and coverage diagnostics.
4. **Portfolio/risk layer:** Gross/net/capacity tiers, constrained portfolios, VaR/ES, drawdown, turnover, and stress diagnostics.
5. **Validation layer:** Subperiods, purged CV, bootstrap intervals, PBO-style overfitting warning, and documented limitations.
6. **Recruiting artifact:** GitHub releases, reports, dashboards, model validation memos, resume bullets, and evidence index.

## Answer to “Is this a trading strategy?”

No. It is not a live-trading strategy and not a market-beating claim. It is a research and model-risk platform that tests whether factor ideas survive realistic data, cost, capacity, risk, and validation discipline.

## Answer to “What went wrong or failed?”

The public MVP had weak or negative composite IC and lacked PIT fundamentals for value/quality. The validation layer also retained a PBO-style overfitting warning. I kept those results visible because the goal is credible research hygiene, not cherry-picked performance.
