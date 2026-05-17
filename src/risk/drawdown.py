"""Drawdown utilities for portfolio risk reporting."""

from __future__ import annotations

import pandas as pd


def cumulative_wealth(returns: pd.Series, start: float = 1.0) -> pd.Series:
    """Return cumulative wealth path from a daily return series."""
    clean = pd.to_numeric(returns, errors="coerce").fillna(0.0).astype(float)
    return start * (1.0 + clean).cumprod()


def drawdown_series(returns: pd.Series) -> pd.DataFrame:
    """Compute wealth, running peak, and drawdown for a return series.

    Drawdown is reported as a negative percentage return from the running peak.
    """
    wealth = cumulative_wealth(returns)
    running_peak = wealth.cummax()
    drawdown = wealth / running_peak - 1.0
    return pd.DataFrame({"wealth": wealth, "running_peak": running_peak, "drawdown": drawdown})


def max_drawdown(returns: pd.Series) -> float:
    """Return maximum drawdown as a negative number."""
    frame = drawdown_series(returns)
    if frame.empty:
        return float("nan")
    return float(frame["drawdown"].min())
