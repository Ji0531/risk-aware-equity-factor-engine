# GitHub Release Notes — v1.0.0

## Risk-Aware Equity Factor Portfolio Engine

**Positioning:** This is not a market-beating claim and not a live-trading claim. It is a reproducible research and risk engine that tests factor ideas through point-in-time controls, transaction costs, capacity, constrained optimization, VaR/ES, stress testing, conservative regime overlays, and validation diagnostics.

## What is included

- Public-route price/factor/macro ingestion with PIT audit logs.
- Momentum, low-volatility, liquidity, and deferred value/quality signal framework.
- Signal diagnostics: IC, rank IC, IC decay, quintile spreads, missingness, correlations, turnover.
- Baseline portfolios and constrained MVO portfolios.
- Gross, linear-net, spread-net, impact-net, and capacity-adjusted performance tiers.
- Cost/capacity diagnostics including ADV participation and capacity curves.
- Risk layer: drawdown, VaR/ES, VaR exceptions, FF5+MOM attribution, sector exposure, stress losses, risk contribution.
- Rule-based conservative regime overlay with ablation and HMM disabled diagnostic.
- Validation layer: subperiods, cost sensitivity, purged CV, bootstrap, PBO-style proxy, failure memo.
- Streamlit dashboard and generated final report / model validation memo.

## Headline conclusion

```text
research_supported_with_limitations
```

Seven of eight validation dimensions passed. The PBO-style proxy failed, so strategy-selection claims are intentionally downgraded.

## Known limitations

- This release is not live trading advice and should not be described as a deployable strategy.
- Public MVP route uses a current large-cap universe and must disclose survivorship limitations.
- WRDS CRSP/Compustat/CCM access is confirmed but the WRDS-enhanced route is a next extension.
- Value and quality are deferred until PIT fundamentals are connected.
- Spread/impact/capacity models are approximations.
- Initial-build ADV participation may require staged execution.
- 99% VaR exception rates and stress scenario calibration require monitoring.

## Suggested assets to attach to the GitHub release

- `docs/final_report.pdf`
- `docs/final_report.html`
- `docs/model_validation_memo.md`
- `docs/recruiter_readme.md`
- Optional screenshot of the Streamlit dashboard Overview page.
