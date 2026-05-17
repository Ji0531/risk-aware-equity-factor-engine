"""Cross-sectional signal preprocessing."""

from __future__ import annotations

import pandas as pd


def winsorize_by_date(
    df: pd.DataFrame,
    value_col: str,
    date_col: str = "signal_date",
    lower_q: float = 0.01,
    upper_q: float = 0.99,
) -> pd.Series:
    """Winsorize a signal cross-sectionally by date."""
    def _clip(x: pd.Series) -> pd.Series:
        lo, hi = x.quantile(lower_q), x.quantile(upper_q)
        return x.clip(lo, hi)
    return df.groupby(date_col)[value_col].transform(_clip)


def zscore_by_date(
    df: pd.DataFrame,
    value_col: str,
    date_col: str = "signal_date",
) -> pd.Series:
    """Convert a signal to cross-sectional z-scores by date."""
    def _z(x: pd.Series) -> pd.Series:
        std = x.std(ddof=0)
        if pd.isna(std) or std == 0:
            return pd.Series(0.0, index=x.index)
        return (x - x.mean()) / std
    return df.groupby(date_col)[value_col].transform(_z)


def sector_neutralize(
    df: pd.DataFrame,
    value_col: str,
    date_col: str = "signal_date",
    sector_col: str = "sector",
) -> pd.Series:
    """Subtract sector mean from a cross-sectional signal."""
    required = {value_col, date_col, sector_col}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns for sector neutralization: {sorted(missing)}")
    sector_mean = df.groupby([date_col, sector_col])[value_col].transform("mean")
    return df[value_col] - sector_mean
