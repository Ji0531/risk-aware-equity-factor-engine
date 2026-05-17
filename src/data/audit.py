"""Data audit utilities."""

from __future__ import annotations

import pandas as pd


def summarize_missingness(df: pd.DataFrame, group_col: str | None = None) -> pd.DataFrame:
    """Return missingness rates overall or by group."""
    if group_col is None:
        return df.isna().mean().rename("missing_rate").reset_index(names="column")
    return (
        df.groupby(group_col)
        .apply(lambda x: x.isna().mean(), include_groups=False)
        .reset_index()
    )
