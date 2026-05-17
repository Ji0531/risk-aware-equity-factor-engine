"""Historical VaR and Expected Shortfall utilities."""

from __future__ import annotations

import pandas as pd


def historical_var(returns: pd.Series, level: float = 0.95) -> float:
    """Return positive loss VaR at confidence level."""
    clean = returns.dropna().astype(float)
    if clean.empty:
        raise ValueError("returns must contain at least one non-null value")
    return float(-clean.quantile(1.0 - level))


def historical_es(returns: pd.Series, level: float = 0.95) -> float:
    """Return positive loss Expected Shortfall at confidence level."""
    clean = returns.dropna().astype(float)
    if clean.empty:
        raise ValueError("returns must contain at least one non-null value")
    threshold = clean.quantile(1.0 - level)
    tail = clean[clean <= threshold]
    return float(-tail.mean())
