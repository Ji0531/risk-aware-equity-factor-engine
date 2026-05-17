"""Low-volatility signal calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_lowvol_signal(
    prices: pd.DataFrame,
    security_col: str = "security_id",
    date_col: str = "trade_date",
    return_col: str = "ret_adj",
    lookback_days: int = 126,
    annualization: int = 252,
) -> pd.DataFrame:
    """Compute negative realized volatility, so higher score means lower volatility."""
    required = {security_col, date_col, return_col}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"Missing columns for low-vol signal: {sorted(missing)}")
    df = prices[[security_col, date_col, return_col]].copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values([security_col, date_col])
    vol = (
        df.groupby(security_col)[return_col]
        .rolling(lookback_days, min_periods=lookback_days)
        .std()
        .reset_index(level=0, drop=True)
        * np.sqrt(annualization)
    )
    df["lowvol"] = -vol
    return df[[security_col, date_col, "lowvol"]]
