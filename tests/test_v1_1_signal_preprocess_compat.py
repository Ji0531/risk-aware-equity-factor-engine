from __future__ import annotations

import pandas as pd
import pytest

from src.signals.preprocess import cross_sectional_zscore, winsorize_series
from src.signals.fundamental_signals import add_value_quality_signals


def test_v1_1_wrds_fundamental_signal_import_compatibility() -> None:
    frame = pd.DataFrame(
        {
            "signal_date": ["2021-06-30", "2021-06-30", "2021-06-30"],
            "security_id": ["A", "B", "C"],
            "filing_date": ["2021-03-01", "2021-03-01", "2021-03-01"],
            "book_equity": [100.0, 80.0, 50.0],
            "market_cap": [200.0, 400.0, 100.0],
            "total_assets": [200.0, 200.0, 200.0],
            "gross_profit": [100.0, 50.0, 25.0],
            "accruals": [0.0, 10.0, 20.0],
            "leverage": [0.2, 0.4, 0.6],
        }
    )
    out = add_value_quality_signals(frame)
    assert {"value_raw", "quality_raw", "value_z", "quality_z"}.issubset(out.columns)
    assert out["value_z"].notna().sum() == 3
    assert out["quality_z"].notna().sum() == 3


def test_winsorize_series_and_cross_sectional_zscore_contract() -> None:
    raw = pd.Series([1.0, 2.0, 100.0, None])
    clipped = winsorize_series(raw, lower=0.0, upper=0.75)
    assert clipped.iloc[2] <= 51.0
    z = cross_sectional_zscore(clipped)
    assert z.notna().sum() == 3
    assert z.dropna().mean() == pytest.approx(0.0)
    assert z.dropna().std(ddof=0) == pytest.approx(1.0)
