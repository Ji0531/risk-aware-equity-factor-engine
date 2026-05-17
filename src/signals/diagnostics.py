"""Signal diagnostics such as IC and spread returns."""

from __future__ import annotations

import pandas as pd


def information_coefficient(
    df: pd.DataFrame,
    signal_col: str,
    forward_return_col: str,
    date_col: str = "signal_date",
    method: str = "pearson",
) -> pd.DataFrame:
    """Compute cross-sectional IC by date."""
    rows = []
    for dt, x in df.groupby(date_col):
        valid = x[[signal_col, forward_return_col]].dropna()
        if len(valid) < 3:
            ic = float("nan")
        else:
            ic = valid[signal_col].corr(valid[forward_return_col], method=method)
        rows.append({date_col: dt, f"{method}_ic": ic, "n": len(valid)})
    return pd.DataFrame(rows)
