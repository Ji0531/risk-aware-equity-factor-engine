"""Transaction cost model utilities.

The functions in this module are intentionally simple and auditable.  They are
used both by unit tests and by the Week 5 cost/capacity pipeline.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def linear_cost(notional_traded: pd.Series, cost_bps: float) -> float:
    """Linear cost in dollars from notional traded and basis points."""
    notional = pd.to_numeric(notional_traded, errors="coerce").abs().fillna(0.0)
    return float(notional.sum() * cost_bps / 10_000.0)


def spread_cost(notional_traded: pd.Series, half_spread_bps: pd.Series | float) -> float:
    """Spread cost in dollars using half-spread basis points."""
    notional = pd.to_numeric(notional_traded, errors="coerce").abs().fillna(0.0)
    if isinstance(half_spread_bps, pd.Series):
        hs = pd.to_numeric(half_spread_bps.reindex(notional.index), errors="coerce").fillna(0.0)
    else:
        hs = float(half_spread_bps)
    return float((notional * hs / 10_000.0).sum())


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
    q = pd.to_numeric(shares_traded, errors="coerce").abs().fillna(0.0)
    price = pd.to_numeric(prices, errors="coerce").reindex(q.index).fillna(0.0)
    adv = pd.to_numeric(adv_shares, errors="coerce").reindex(q.index).replace(0, np.nan)
    vol = pd.to_numeric(volatility, errors="coerce").reindex(q.index).fillna(0.0)
    participation = (q / adv).replace([np.inf, -np.inf], np.nan).clip(lower=0).fillna(0.0)
    impact_fraction = impact_coefficient * vol * np.sqrt(participation)
    return float((impact_fraction * q * price).sum())


def participation_rate(notional_traded: pd.Series, adv_dollars: pd.Series) -> pd.Series:
    """Dollar ADV participation rate, robust to missing or zero ADV."""
    notional = pd.to_numeric(notional_traded, errors="coerce").abs().fillna(0.0)
    adv = pd.to_numeric(adv_dollars, errors="coerce").reindex(notional.index).replace(0, np.nan)
    return (notional / adv).replace([np.inf, -np.inf], np.nan)


def infer_half_spread_bps(
    dollar_volume: pd.Series,
    high_threshold: float = 1_000_000_000.0,
    medium_threshold: float = 100_000_000.0,
    high_bps: float = 1.0,
    medium_bps: float = 5.0,
    low_bps: float = 15.0,
) -> pd.Series:
    """Infer a conservative half-spread proxy from dollar volume tiers."""
    dv = pd.to_numeric(dollar_volume, errors="coerce")
    return pd.Series(
        np.select([dv >= high_threshold, dv >= medium_threshold], [high_bps, medium_bps], default=low_bps),
        index=dv.index,
        dtype="float64",
    )


def square_root_impact_cost_from_notional(
    notional_traded: pd.Series,
    adv_dollars: pd.Series,
    volatility: pd.Series,
    impact_coefficient: float = 0.10,
    volatility_floor: float = 0.0025,
) -> pd.Series:
    """Per-row square-root impact dollars from notional, ADV dollars, and volatility.

    Formula: ``|N| * Y * max(sigma, floor) * sqrt(|N| / ADV)``.
    """
    notional = pd.to_numeric(notional_traded, errors="coerce").abs().fillna(0.0)
    adv = pd.to_numeric(adv_dollars, errors="coerce").reindex(notional.index).replace(0, np.nan)
    vol = pd.to_numeric(volatility, errors="coerce").reindex(notional.index).fillna(volatility_floor)
    vol = vol.clip(lower=volatility_floor)
    part = (notional / adv).replace([np.inf, -np.inf], np.nan).clip(lower=0).fillna(0.0)
    return notional * float(impact_coefficient) * vol * np.sqrt(part)
