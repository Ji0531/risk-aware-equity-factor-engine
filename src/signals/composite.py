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
    values = df[signal_cols].apply(pd.to_numeric, errors="coerce")
    return values.mean(axis=1, skipna=True)


def _numeric_signal_frame(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Return selected columns as float-compatible numeric values.

    WRDS fundamentals and intermediate signal frames may contain pandas ``pd.NA``
    scalars in object-dtype columns. Calling ``astype('float64')`` directly on
    those columns can fail in recent pandas versions. ``pd.to_numeric`` with
    ``errors='coerce'`` converts nullable missing markers and other non-numeric
    values to numeric NaN, which is the right representation for row-wise signal
    availability accounting.
    """

    out = pd.DataFrame(index=df.index)
    for col in columns:
        out[col] = pd.to_numeric(df[col], errors="coerce")
    return out.astype("float64")


def weighted_composite(
    df: pd.DataFrame,
    weights: dict[str, float],
    *,
    min_non_missing: int = 1,
) -> pd.Series:
    """Compute a row-wise weighted average over available signal columns.

    Weights are renormalized over the non-missing components for each
    security/date. This avoids dropping a security merely because a deferred or
    unavailable component such as value or quality is missing. Rows with fewer
    than ``min_non_missing`` components are returned as NaN.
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

    columns = list(weights)
    values = _numeric_signal_frame(df, columns)
    notna = values.notna()
    effective_weights = notna.mul(weight_series, axis=1)
    denom = effective_weights.sum(axis=1)
    count = notna.sum(axis=1)

    weighted_sum = values.mul(weight_series, axis=1).sum(axis=1, skipna=True)
    score = weighted_sum / denom
    score = score.where((denom > 0) & (count >= min_non_missing))
    return score.astype("float64")
