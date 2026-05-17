# Final Report Draft

## 1. Executive Summary

This project evaluates whether established equity factor ideas can survive point-in-time data controls, transaction costs, capacity, risk attribution, stress testing, and validation discipline. It does not claim to be live trading advice.

## 2. Research Question and Investment Hypothesis

Pre-registered questions:

1. Signal validity.
2. Implementation validity.
3. Risk validity.
4. Regime overlay validity.
5. Robustness.

## 3. Literature Review and Design Implications

To be completed after benchmark replication.

## 4. Data Architecture and Point-in-Time Controls

The information set at rebalance date `t` may only contain prices, volume, fundamentals, and macro observations whose source timestamps, filing dates, or release dates are no later than `t`.

## 5. Universe Construction and Data Audit

MVP uses a public-only liquid large-cap seed universe. Survivorship and delisting limitations are disclosed.

## 6. Signal Definitions and Diagnostics

MVP begins with momentum 12-1, low volatility, and liquidity. Value and quality remain disabled until PIT fundamentals are implemented.

## 7. Portfolio Construction and Constraints

Build ladder: equal-weight benchmark, rank-weight long-only tilt, optional long-short research portfolio, constrained MVO, CVaR, HRP/ERC robustness.

## 8. Transaction Costs, Liquidity, and Capacity

Every result table must include gross, linear-net, spread-net, impact-net, and capacity-adjusted results.

## 9. Risk Metrics, Factor Attribution, and Stress Testing

To be populated after baseline backtest.

## 10. Regime Overlay and Conservative Exposure Control

Regime is a risk overlay, not a main alpha engine.

## 11. Backtesting Methodology and Validation Protocol

Walk-forward first; purged and embargoed validation for overlapping labels.

## 12. Results: Gross, Net, Impact-Net, Capacity-Adjusted

Blocked until data audit and signal diagnostics gates pass.

## 13. Robustness, Negative Results, and Failure Cases

Negative results will be documented rather than hidden.

## 14. Model Risk Memo

See `docs/model_validation_memo.md`.

## 15. Limitations and Next Extensions

Public-only data limitations, survivorship risk, spread proxy error, and execution simplification must be explicit.

## 16. Appendix: SQL, Pseudocode, Configs, Unit Tests

See `sql/`, `configs/`, and `tests/`.
