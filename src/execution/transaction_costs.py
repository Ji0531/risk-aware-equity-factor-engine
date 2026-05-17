"""Transaction cost model utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd


def linear_cost(notional_traded: pd.Series, cost_bps: float) -> float:
    """Linear cost in dollars from notional traded and basis points."""
    return float(notional_traded.abs().sum() * cost_bps / 10_000.0)


def spread_cost(notional_traded: pd.Series, half_spread_bps: pd.Series | float) -> float:
    """Spread cost in dollars using half-spread basis points."""
    return float((notional_traded.abs() * half_spread_bps / 10_000.0).sum())


def square_root_impact_cost(
    shares_traded: pd.Series,
    prices: pd.Series,
    adv_shares: pd.Series,
    volatility: pd.Series,
    impact_coefficient: float = 0.10,
) -> float:
    """Square-root impact cost proxy in dollars.

    Cost per security = Y * sigma * sqrt(|Q| / ADV) * |Q| * price.
    """
    q = shares_traded.abs().astype(float)
    adv = adv_shares.astype(float).replace(0, np.nan)
    participation = (q / adv).clip(lower=0).fillna(0.0)
    impact_fraction = impact_coefficient * volatility.astype(float).fillna(0.0) * np.sqrt(participation)
    return float((impact_fraction * q * prices.astype(float)).sum())
