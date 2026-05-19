# v1.2.0 WRDS Portfolio Engine Import Hotfix

Fixes the initial v1.2 scaffold mismatch where tests imported
`src.backtest.wrds_portfolio_engine` while the implementation file was
`src.backtest.wrds_portfolio_risk`.

Changes:
- Adds `src/backtest/wrds_portfolio_engine.py` compatibility shim.
- Adds `_cap_and_normalize()` compatibility alias.
- Accepts both `method` and older `weighting` strategy keys.
- Accepts both `execution` and older `costs` cost config keys.
- Accepts both `annualization` and `annualization_factor` risk config keys.
- Writes both `wrds_portfolio_risk_report.md` and legacy `wrds_portfolio_report.md`.
