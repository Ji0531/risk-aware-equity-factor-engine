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


def weighted_composite(
    df: pd.DataFrame,
    weights: dict[str, float],
    *,
    min_non_missing: int = 1,
) -> pd.Series:
    """Compute a row-wise weighted average over available signal columns.

    Weights are renormalized over the non-missing components for each security/date.
    This avoids dropping a security merely because a deferred component such as value
    or quality is unavailable. Rows with fewer than ``min_non_missing`` components
    are returned as NaN.
    """
    if not weights:
        raise ValueError("weights must not be empty")
    if min_non_missing < 1:
        raise ValueError("min_non_missing must be at least 1")
    missing = [col for col in weights if col not in df.columns]
    if missing:
        raise ValueError(f"Missing signal columns: {missing}")
    weight_series = pd.Series(weights, dtype="float64")
    if (weight_series < 0).any():
        raise ValueError("signal weights must be non-negative")
    if weight_series.sum() <= 0:
        raise ValueError("at least one signal weight must be positive")

    values = df[list(weights)].astype("float64")
    notna = values.notna()
    effective_weights = notna.mul(weight_series, axis=1)
    denom = effective_weights.sum(axis=1)
    count = notna.sum(axis=1)
    score = values.mul(weight_series, axis=1).sum(axis=1, skipna=True) / denom
    score = score.where((denom > 0) & (count >= min_non_missing))
    return score
