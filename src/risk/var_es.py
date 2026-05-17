"""Historical VaR and Expected Shortfall utilities.

All functions report VaR/ES as positive loss magnitudes.  A 95% VaR of 0.02
therefore means a two percent one-period loss threshold.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def historical_var(returns: pd.Series, level: float = 0.95) -> float:
    """Return positive-loss historical VaR at confidence level."""
    clean = pd.to_numeric(returns, errors="coerce").dropna().astype(float)
    if clean.empty:
        raise ValueError("returns must contain at least one non-null value")
    return float(-clean.quantile(1.0 - level))


def historical_es(returns: pd.Series, level: float = 0.95) -> float:
    """Return positive-loss historical Expected Shortfall at confidence level."""
    clean = pd.to_numeric(returns, errors="coerce").dropna().astype(float)
    if clean.empty:
        raise ValueError("returns must contain at least one non-null value")
    threshold = clean.quantile(1.0 - level)
    tail = clean[clean <= threshold]
    if tail.empty:
        return float("nan")
    return float(-tail.mean())


def rolling_historical_var_es(
    returns: pd.Series,
    *,
    levels: tuple[float, ...] = (0.95, 0.99),
    window: int = 252,
    min_periods: int = 126,
) -> pd.DataFrame:
    """Compute rolling historical VaR/ES and exception flags.

    The rolling risk estimate for date t uses returns strictly before date t via
    ``shift(1)``.  This avoids using the realized loss itself to set the VaR
    threshold for the exception test.
    """
    clean = pd.to_numeric(returns, errors="coerce").astype(float)
    hist = clean.shift(1)
    out = pd.DataFrame(index=clean.index)
    out["return"] = clean
    for level in levels:
        suffix = str(int(round(level * 100)))
        q = hist.rolling(window=window, min_periods=min_periods).quantile(1.0 - level)
        out[f"var_{suffix}"] = -q

        def _es(values: np.ndarray) -> float:
            vals = pd.Series(values).dropna().astype(float)
            if vals.empty:
                return float("nan")
            threshold = vals.quantile(1.0 - level)
            tail = vals[vals <= threshold]
            return float(-tail.mean()) if not tail.empty else float("nan")

        out[f"es_{suffix}"] = hist.rolling(window=window, min_periods=min_periods).apply(_es, raw=True)
        out[f"var_{suffix}_exception"] = (-clean > out[f"var_{suffix}"]).astype("boolean")
    return out


def summarize_var_exceptions(timeline: pd.DataFrame, levels: tuple[float, ...] = (0.95, 0.99)) -> pd.DataFrame:
    """Summarize VaR exception counts and expected counts for a timeline table."""
    rows: list[dict[str, float | str | int]] = []
    group_cols = [c for c in ["run_id", "strategy", "cost_tier"] if c in timeline.columns]
    for keys, group in timeline.groupby(group_cols, dropna=False) if group_cols else [((), timeline)]:
        if not isinstance(keys, tuple):
            keys = (keys,)
        base = dict(zip(group_cols, keys))
        n = int(group["return"].notna().sum())
        for level in levels:
            suffix = str(int(round(level * 100)))
            col = f"var_{suffix}_exception"
            valid = group[col].dropna() if col in group else pd.Series(dtype=bool)
            exceptions = int(valid.sum()) if not valid.empty else 0
            row = dict(base)
            row.update(
                {
                    "level": level,
                    "n_observations": n,
                    "exception_count": exceptions,
                    "expected_exception_count": n * (1.0 - level),
                    "exception_rate": exceptions / n if n else float("nan"),
                }
            )
            rows.append(row)
    return pd.DataFrame(rows)
