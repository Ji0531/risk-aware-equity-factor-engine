# Model Validation Memo

## 1. Model purpose

- Cross-sectional equity ranking.
- Risk-aware portfolio construction.
- Research backtesting.
- Not live trading advice.

## 2. Data assumptions

- PIT availability must be checked by source timestamp, filing date, or release date.
- Public-only MVP may use a survivorship-biased large-cap seed universe.
- Delisting returns are unavailable in the MVP.
- Corporate actions rely on adjusted prices from the selected vendor.
- Fundamentals are disabled until PIT filing-date logic is implemented.

## 3. Methodology assumptions

- Initial factor scores are linear and equal-weighted.
- Stationarity is limited and will be tested through subperiod analysis.
- Covariance estimation is unstable and requires shrinkage/fallback logic later.
- Transaction costs are approximations and must be sensitivity-tested.
- Regime overlay is for risk control, not alpha timing.

## 4. Implementation controls

- Unit tests for PIT alignment, schema initialization, cost model, VaR/ES, and purged CV.
- Config files lock experiment assumptions.
- Deterministic seeds where applicable.
- DuckDB schema for reproducible local storage.
- Solver diagnostics required once optimizer is implemented.

## 5. Validation results

Pending implementation.

## 6. Known limitations

- Survivorship risk in public-only universe.
- Spread proxy error.
- Unobserved borrow costs for long-short strategies.
- Execution simplification.
- Vendor data inconsistency.

## 7. Monitoring plan

- IC decay.
- Turnover spikes.
- VaR exceptions.
- Capacity breaches.
- Regime instability.
- Exposure drift.

## 8. Go/no-go decision

Current status: **Research-only scaffold. Not deployable.**
