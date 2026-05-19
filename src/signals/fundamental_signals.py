"""PIT value and quality signal utilities for WRDS fundamentals."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.signals.preprocess import cross_sectional_zscore, winsorize_series


def compute_quality_raw(frame: pd.DataFrame) -> pd.Series:
    """Compute a transparent quality proxy.

    quality = gross_profitability - accruals_scaled - leverage
    """

    assets = pd.to_numeric(frame["total_assets"], errors="coerce").replace(0, np.nan)
    gross_profitability = pd.to_numeric(frame["gross_profit"], errors="coerce") / assets
    accruals_scaled = pd.to_numeric(frame["accruals"], errors="coerce") / assets
    leverage = pd.to_numeric(frame["leverage"], errors="coerce")
    return (gross_profitability - accruals_scaled - leverage).replace([np.inf, -np.inf], np.nan)


def compute_value_raw(frame: pd.DataFrame) -> pd.Series:
    """Compute log book-to-market from PIT fundamentals and market cap."""

    book = pd.to_numeric(frame["book_equity"], errors="coerce")
    market_cap = pd.to_numeric(frame["market_cap"], errors="coerce")
    ratio = (book / market_cap).where((book > 0) & (market_cap > 0))
    return np.log(ratio).replace([np.inf, -np.inf], np.nan)


def add_value_quality_signals(frame: pd.DataFrame, winsor_limits: tuple[float, float] = (0.01, 0.99)) -> pd.DataFrame:
    """Add raw and z-scored value/quality columns by signal date."""

    if frame.empty:
        return frame.copy()
    out = frame.copy()
    out["value_raw"] = compute_value_raw(out)
    out["quality_raw"] = compute_quality_raw(out)

    pieces: list[pd.DataFrame] = []
    for _, g in out.groupby("signal_date", sort=True):
        local = g.copy()
        for src, dst in [("value_raw", "value_z"), ("quality_raw", "quality_z")]:
            clipped = winsorize_series(local[src], lower=winsor_limits[0], upper=winsor_limits[1])
            local[dst] = cross_sectional_zscore(clipped)
        pieces.append(local)
    return pd.concat(pieces, ignore_index=True)


def assert_fundamental_pit_alignment(frame: pd.DataFrame) -> None:
    """Raise if any filing date is later than signal date."""

    if frame.empty:
        return
    signal_dates = pd.to_datetime(frame["signal_date"])
    filing_dates = pd.to_datetime(frame["filing_date"])
    bad = frame.loc[filing_dates > signal_dates]
    if not bad.empty:
        raise AssertionError(f"Found {len(bad)} fundamental rows with filing_date > signal_date")
