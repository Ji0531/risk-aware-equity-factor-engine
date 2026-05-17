# Model Validation Memo

## 1. Model purpose

The model supports cross-sectional equity ranking, risk-aware portfolio construction, and research backtesting. It is not live trading advice and is not approved for deployment.

## 2. Data assumptions

- Public route uses liquid U.S. large caps and must disclose survivorship risk.
- Prices and volume are ingested into a DuckDB research database.
- French factor benchmarks support factor attribution.
- Macro/regime features are release-date-aware where available and otherwise treated as diagnostics.
- Value and quality are deferred until PIT fundamentals are connected.

## 3. Methodology assumptions

- Signals are linear, transparent, and intentionally simple.
- Covariance estimates are sample/Ledoit-Wolf style approximations.
- Transaction costs use linear, spread-proxy, and square-root-impact approximations.
- Regime overlay uses prior risk states for exposure scaling, not alpha prediction.

## 4. Implementation controls

- Config-driven experiments.
- PIT audit tests.
- Unit tests for data, signals, costs, capacity, optimizer, VaR/ES, regime, validation, and packaging.
- Solver diagnostics and fallback path for constrained optimization.
- Generated reports read from artifacts, not from hardcoded headline numbers.

## 5. Validation results

Overall validation gate passed: `True`.
Recommended conclusion: `research_supported_with_limitations`.
Passed dimensions: `7` of `8`.

PBO proxy = 0.5857; pbo dimension failed, so strategy-selection claims are downgraded.

## 6. Known limitations

- Public-only current-constituent universe limits institutional inference.
- No delisting-return adjustment in public MVP route.
- Spread and impact proxies are approximations.
- Borrow costs are not modeled for long-short portfolios.
- Initial-build ADV participation may require staged execution.
- 99% VaR exceptions and stress scenario calibration require monitoring.

## 7. Monitoring plan

Monitor IC decay, turnover spikes, capacity breaches, VaR exceptions, solver failures, exposure drift, factor attribution drift, and regime-state instability.

## 8. Go/no-go decision

```text
research_supported_with_limitations
```

Do not describe this as a deployable strategy until the WRDS-enhanced route and a more formal validation cycle are complete.
