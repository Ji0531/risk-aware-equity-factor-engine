"""Momentum signal calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_momentum_12_1(
    prices: pd.DataFrame,
    security_col: str = "security_id",
    date_col: str = "trade_date",
    return_col: str = "ret_adj",
    lookback_days: int = 252,
    skip_days: int = 21,
) -> pd.DataFrame:
    """Compute daily approximation of 12-1 momentum for each security.

    Momentum at date t uses returns ending `skip_days` before t and starting
    `lookback_days` before t. The implementation shifts before rolling, so it
    does not use the current or most recent skip-window returns.
    """
    required = {security_col, date_col, return_col}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"Missing columns for momentum: {sorted(missing)}")

    df = prices[[security_col, date_col, return_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values([security_col, date_col])

    window = lookback_days - skip_days
    if window <= 0:
        raise ValueError("lookback_days must be greater than skip_days")

    shifted = (1.0 + df[return_col].astype(float)).groupby(df[security_col]).shift(skip_days)
    df["momentum_12_1"] = shifted.groupby(df[security_col]).transform(
        lambda s: s.rolling(window, min_periods=window).apply(np.prod, raw=True) - 1.0
    )
    return df[[security_col, date_col, "momentum_12_1"]]
