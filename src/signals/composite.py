"""Composite signal construction."""

from __future__ import annotations

import pandas as pd


def equal_weight_composite(df: pd.DataFrame, signal_cols: list[str]) -> pd.Series:
    """Average available signal columns without optimizing weights."""
    if not signal_cols:
        raise ValueError("signal_cols must not be empty")
    missing = [col for col in signal_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing signal columns: {missing}")
    return df[signal_cols].mean(axis=1, skipna=True)
