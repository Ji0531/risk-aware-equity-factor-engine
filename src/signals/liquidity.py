"""Liquidity signal and eligibility calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_liquidity_signal(
    prices: pd.DataFrame,
    security_col: str = "security_id",
    date_col: str = "trade_date",
    dollar_volume_col: str = "dollar_volume",
    lookback_days: int = 63,
) -> pd.DataFrame:
    """Compute log rolling average dollar volume.

    This is a liquidity screen/penalty, not an alpha claim.
    """
    required = {security_col, date_col, dollar_volume_col}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"Missing columns for liquidity signal: {sorted(missing)}")
    df = prices[[security_col, date_col, dollar_volume_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values([security_col, date_col])
    rolling_dv = (
        df.groupby(security_col)[dollar_volume_col]
        .rolling(lookback_days, min_periods=lookback_days)
        .mean()
        .reset_index(level=0, drop=True)
    )
    df["liquidity"] = np.log(rolling_dv.clip(lower=1.0))
    return df[[security_col, date_col, "liquidity"]]
