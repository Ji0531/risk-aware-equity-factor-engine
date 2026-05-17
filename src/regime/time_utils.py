"""Datetime normalization helpers for regime/as-of joins.

DuckDB, pandas CSV parsing, and pandas version differences can produce
``datetime64`` columns with different units, for example ``datetime64[ns]`` and
``datetime64[us]``.  ``pandas.merge_asof`` requires the merge keys to have the
same dtype, so the regime layer normalizes all date keys to timezone-naive
``datetime64[ns]`` before as-of joins.
"""

from __future__ import annotations

import pandas as pd


def to_datetime64ns(values: pd.Series | pd.Index | list | tuple) -> pd.Series:
    """Return values as timezone-naive ``datetime64[ns]`` Series.

    Parameters
    ----------
    values:
        Date-like values from CSV, DuckDB, pandas, or NumPy.

    Returns
    -------
    pandas.Series
        Datetime series with exact dtype ``datetime64[ns]``.
    """
    idx = getattr(values, "index", None)
    parsed = pd.to_datetime(values, errors="coerce")
    if isinstance(parsed, pd.DatetimeIndex):
        out = pd.Series(parsed, index=idx)
    else:
        out = pd.Series(parsed, index=idx)

    # Remove timezone if a tz-aware series appears.  The project stores trading
    # and release dates as dates, not as intraday timestamps.
    try:
        if out.dt.tz is not None:
            out = out.dt.tz_convert(None)
    except (AttributeError, TypeError):
        pass

    return out.astype("datetime64[ns]")


def normalize_datetime64ns_column(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    """Return a copy of ``frame`` with ``column`` normalized to datetime64[ns]."""
    if column not in frame.columns:
        raise ValueError(f"missing datetime column: {column}")
    out = frame.copy()
    out[column] = to_datetime64ns(out[column]).to_numpy(dtype="datetime64[ns]")
    return out
