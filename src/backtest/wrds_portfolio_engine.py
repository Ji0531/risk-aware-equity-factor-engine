"""Compatibility wrapper for the v1.2.0 WRDS portfolio/risk engine.

The first v1.2 scaffold named this module ``wrds_portfolio_engine`` while the
implementation file was named ``wrds_portfolio_risk``. Keep this shim so tests,
runbooks, and future notebooks can import either name.
"""

from __future__ import annotations

from src.backtest.wrds_portfolio_risk import (
    _cap_and_normalize,
    acceptance_summary,
    build_daily_returns,
    build_monthly_weights,
    build_public_comparison,
    equal_weight,
    historical_var_es,
    rank_long_only,
    read_wrds_inputs,
    run_wrds_portfolio_risk,
    summarize_returns,
)

__all__ = [
    "_cap_and_normalize",
    "acceptance_summary",
    "build_daily_returns",
    "build_monthly_weights",
    "build_public_comparison",
    "equal_weight",
    "historical_var_es",
    "rank_long_only",
    "read_wrds_inputs",
    "run_wrds_portfolio_risk",
    "summarize_returns",
]
