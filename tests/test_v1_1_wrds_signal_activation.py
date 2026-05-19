from __future__ import annotations

import pandas as pd

from src.signals.wrds_value_quality_pipeline import asof_join_fundamentals_to_signals, value_quality_coverage
from src.signals.fundamental_signals import add_value_quality_signals


def test_asof_join_uses_only_filing_date_on_or_before_signal_date() -> None:
    signals = pd.DataFrame(
        {
            "security_id": ["CRSP:1", "CRSP:1", "CRSP:1"],
            "signal_date": pd.to_datetime(["2020-01-31", "2020-03-31", "2020-06-30"]),
            "momentum_z": [0.1, 0.2, 0.3],
            "lowvol_z": [0.0, 0.1, 0.2],
            "liquidity_z": [0.2, 0.2, 0.2],
            "value_z": [pd.NA, pd.NA, pd.NA],
            "quality_z": [pd.NA, pd.NA, pd.NA],
            "composite_score": [0.1, 0.2, 0.3],
            "source_max_timestamp": pd.to_datetime(["2020-01-31", "2020-03-31", "2020-06-30"]),
        }
    )
    fundamentals = pd.DataFrame(
        {
            "security_id": ["CRSP:1", "CRSP:1"],
            "filing_date": pd.to_datetime(["2020-02-15", "2020-05-15"]),
            "fiscal_period_end": pd.to_datetime(["2019-12-31", "2020-03-31"]),
            "source_form": ["10-Q", "10-Q"],
            "book_equity": [100.0, 110.0],
            "total_assets": [500.0, 520.0],
            "total_liab": [200.0, 210.0],
            "revenue": [100.0, 105.0],
            "gross_profit": [40.0, 45.0],
            "operating_income": [20.0, 22.0],
            "net_income": [10.0, 11.0],
            "capex": [3.0, 3.0],
            "cfo": [12.0, 13.0],
            "accruals": [1.0, 1.0],
            "leverage": [0.4, 0.4],
        }
    )
    market_caps = pd.DataFrame(
        {
            "security_id": ["CRSP:1", "CRSP:1", "CRSP:1"],
            "signal_date": pd.to_datetime(["2020-01-31", "2020-03-31", "2020-06-30"]),
            "market_cap": [1000.0, 1100.0, 1200.0],
        }
    )

    joined = asof_join_fundamentals_to_signals(signals, fundamentals, market_caps)
    assert joined.loc[joined["signal_date"] == pd.Timestamp("2020-01-31"), "filing_date"].isna().all()
    assert joined.loc[joined["signal_date"] == pd.Timestamp("2020-03-31"), "filing_date"].iloc[0] == pd.Timestamp("2020-02-15")
    assert joined.loc[joined["signal_date"] == pd.Timestamp("2020-06-30"), "filing_date"].iloc[0] == pd.Timestamp("2020-05-15")


def test_value_quality_coverage_counts_non_missing_signals() -> None:
    frame = pd.DataFrame(
        {
            "security_id": [f"CRSP:{i}" for i in range(6)],
            "signal_date": [pd.Timestamp("2020-06-30")] * 6,
            "filing_date": [pd.Timestamp("2020-05-15")] * 6,
            "book_equity": [100, 110, 120, 130, 140, 150],
            "market_cap": [1000, 1000, 1000, 1000, 1000, 1000],
            "total_assets": [500, 510, 520, 530, 540, 550],
            "gross_profit": [40, 41, 42, 43, 44, 45],
            "accruals": [1, 2, 1, 2, 1, 2],
            "leverage": [0.4, 0.3, 0.2, 0.5, 0.4, 0.3],
        }
    )
    activated = add_value_quality_signals(frame)
    coverage = value_quality_coverage(activated)
    assert coverage["n_value"].iloc[0] == 6
    assert coverage["n_quality"].iloc[0] == 6
    assert coverage["pct_value"].iloc[0] == 1.0
    assert coverage["pct_quality"].iloc[0] == 1.0


def test_value_quality_coverage_handles_missing_composite_score() -> None:
    frame = pd.DataFrame(
        {
            "security_id": ["CRSP:1", "CRSP:2"],
            "signal_date": [pd.Timestamp("2020-06-30"), pd.Timestamp("2020-06-30")],
            "value_z": [1.0, None],
            "quality_z": [0.5, 0.2],
        }
    )

    coverage = value_quality_coverage(frame)

    assert int(coverage.loc[0, "n_value"]) == 1
    assert int(coverage.loc[0, "n_quality"]) == 2
    assert int(coverage.loc[0, "n_composite"]) == 0
