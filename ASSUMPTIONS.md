# Assumptions

## Data assumptions

- MVP uses public-only data unless WRDS access is confirmed.
- yfinance is acceptable only as a fallback for platform engineering; it is not institutional-grade.
- Current large-cap constituent lists introduce survivorship bias and must be disclosed.
- Fundamentals are not used in the MVP unless filing-date or conservative reporting-lag controls are implemented.
- Macro regime uses realized volatility and drawdown first; FRED/ALFRED vintage-aware macro is stretch.

## Modeling assumptions

- The first composite signal uses equal weights only.
- Liquidity is a screen or penalty, not an alpha claim.
- Regime overlay controls exposure and trading intensity, not aggressive factor rotation.
- Negative results are documented in the report and dashboard.

## Engineering assumptions

- Source code lives under `src/` and notebooks are presentation artifacts only.
- Experiments are config-driven.
- Tests must catch look-ahead leakage and basic cost/risk calculation errors.
- No hardcoded absolute paths.
