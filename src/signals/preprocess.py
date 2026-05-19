"""Cross-sectional signal preprocessing utilities.

The functions in this module operate by rebalance/signal date. They are kept
small and deterministic so the same transformations can be unit-tested outside
of a notebook.
"""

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
    if lower_q < 0 or upper_q > 1 or lower_q >= upper_q:
        raise ValueError("winsorization quantiles must satisfy 0 <= lower < upper <= 1")
    required = {value_col, date_col}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns for winsorization: {sorted(missing)}")

    def _clip(x: pd.Series) -> pd.Series:
        if x.dropna().empty:
            return x
        lo, hi = x.quantile(lower_q), x.quantile(upper_q)
        return x.clip(lo, hi)

    return df.groupby(date_col, dropna=False)[value_col].transform(_clip)


def zscore_by_date(
    df: pd.DataFrame,
    value_col: str,
    date_col: str = "signal_date",
) -> pd.Series:
    """Convert a signal to cross-sectional z-scores by date.

    Constant cross-sections are returned as zeros rather than NaNs. This keeps
    downstream code stable while making weak/no-variation signals visible in
    diagnostics.
    """
    required = {value_col, date_col}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns for z-score: {sorted(missing)}")

    def _z(x: pd.Series) -> pd.Series:
        valid = x.dropna()
        if valid.empty:
            return pd.Series(float("nan"), index=x.index)
        std = valid.std(ddof=0)
        if pd.isna(std) or std == 0:
            return pd.Series(0.0, index=x.index)
        return (x - valid.mean()) / std

    return df.groupby(date_col, dropna=False)[value_col].transform(_z)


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
    sector_mean = df.groupby([date_col, sector_col], dropna=False)[value_col].transform("mean")
    return df[value_col] - sector_mean


def sector_neutralize_with_min_count(
    df: pd.DataFrame,
    value_col: str,
    date_col: str = "signal_date",
    sector_col: str = "sector",
    min_count: int = 2,
) -> pd.Series:
    """Sector-neutralize only when the date-sector cell has enough names.

    A one-name sector would be forced to zero by naive sector demeaning. For an
    MVP universe of 50 names, sparse sectors are common, so small groups keep the
    pre-neutralized value. The final cross-sectional z-score in the pipeline still
    recenters the signal by date.
    """
    if min_count <= 1:
        return sector_neutralize(df, value_col, date_col, sector_col)
    required = {value_col, date_col, sector_col}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns for sector neutralization: {sorted(missing)}")
    group_cols = [date_col, sector_col]
    group_count = df.groupby(group_cols, dropna=False)[value_col].transform("count")
    group_mean = df.groupby(group_cols, dropna=False)[value_col].transform("mean")
    return df[value_col].where(group_count < min_count, df[value_col] - group_mean)


def preprocess_component(
    df: pd.DataFrame,
    raw_col: str,
    output_col: str,
    *,
    date_col: str = "signal_date",
    sector_col: str = "sector",
    lower_q: float = 0.01,
    upper_q: float = 0.99,
    neutralize_sector: bool = True,
    minimum_names_per_sector: int = 2,
) -> pd.DataFrame:
    """Winsorize, z-score, optionally sector-neutralize, and z-score again.

    Returns a copy of ``df`` with the requested ``output_col`` appended.
    """
    out = df.copy()
    win_col = f"_{raw_col}_winsorized"
    z_col = f"_{raw_col}_z_pre_neutral"
    out[win_col] = winsorize_by_date(out, raw_col, date_col, lower_q, upper_q)
    out[z_col] = zscore_by_date(out, win_col, date_col)
    if neutralize_sector and sector_col in out.columns:
        neutral_col = f"_{raw_col}_sector_neutral"
        out[neutral_col] = sector_neutralize_with_min_count(
            out,
            z_col,
            date_col=date_col,
            sector_col=sector_col,
            min_count=minimum_names_per_sector,
        )
        out[output_col] = zscore_by_date(out, neutral_col, date_col)
    else:
        out[output_col] = out[z_col]
    helper_cols = [col for col in out.columns if col.startswith(f"_{raw_col}_")]
    return out.drop(columns=helper_cols)


def winsorize_series(
    series: pd.Series,
    lower: float = 0.01,
    upper: float = 0.99,
) -> pd.Series:
    """Winsorize a single cross-section represented as a Series.

    This compatibility helper is used by the WRDS fundamental signal layer,
    where value and quality are already grouped by signal_date before the
    function is called. Existing Week 3 code uses ``winsorize_by_date`` for
    panel-shaped data; this helper preserves the same quantile/clip behavior
    for one cross-section.
    """
    if lower < 0 or upper > 1 or lower >= upper:
        raise ValueError("winsorization quantiles must satisfy 0 <= lower < upper <= 1")
    out = pd.to_numeric(series, errors="coerce").copy()
    valid = out.dropna()
    if valid.empty:
        return out
    lo = valid.quantile(lower)
    hi = valid.quantile(upper)
    return out.clip(lo, hi)


def cross_sectional_zscore(series: pd.Series) -> pd.Series:
    """Z-score a single cross-section represented as a Series.

    NaNs remain NaN. Constant non-null cross-sections are returned as zeros for
    the non-null entries, matching the stable behavior used by ``zscore_by_date``.
    """
    out = pd.to_numeric(series, errors="coerce").copy()
    valid = out.dropna()
    if valid.empty:
        return pd.Series(float("nan"), index=out.index)
    std = valid.std(ddof=0)
    if pd.isna(std) or std == 0:
        z = pd.Series(float("nan"), index=out.index)
        z.loc[valid.index] = 0.0
        return z
    return (out - valid.mean()) / std
