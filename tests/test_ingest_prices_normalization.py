from datetime import datetime

import pandas as pd
import pytest

from src.data.ingest_prices import (
    finalize_price_frame,
    normalize_alpha_vantage_payload,
    normalize_tiingo_payload,
)


def test_normalize_tiingo_payload_computes_adjusted_returns_and_dollar_volume():
    payload = [
        {"date": "2024-01-02T00:00:00.000Z", "open": 10, "high": 11, "low": 9, "close": 10, "adjClose": 10, "volume": 1000},
        {"date": "2024-01-03T00:00:00.000Z", "open": 10, "high": 12, "low": 10, "close": 11, "adjClose": 11, "volume": 2000},
    ]
    df = normalize_tiingo_payload("AAPL", payload, source_timestamp=datetime(2024, 1, 4))
    assert list(df["security_id"].unique()) == ["US:AAPL"]
    assert df.loc[df["trade_date"] == pd.Timestamp("2024-01-03").date(), "ret_adj"].iloc[0] == pytest.approx(0.1)
    assert df.loc[df["trade_date"] == pd.Timestamp("2024-01-03").date(), "dollar_volume"].iloc[0] == 22000
    assert df["vendor"].iloc[0] == "tiingo"


def test_normalize_alpha_vantage_payload_parses_daily_adjusted_schema():
    payload = {
        "Time Series (Daily)": {
            "2024-01-03": {
                "1. open": "10",
                "2. high": "12",
                "3. low": "10",
                "4. close": "11",
                "5. adjusted close": "11",
                "6. volume": "2000",
            },
            "2024-01-02": {
                "1. open": "10",
                "2. high": "11",
                "3. low": "9",
                "4. close": "10",
                "5. adjusted close": "10",
                "6. volume": "1000",
            },
        }
    }
    df = normalize_alpha_vantage_payload("MSFT", payload, source_timestamp=datetime(2024, 1, 4))
    assert df.iloc[0]["trade_date"] == pd.Timestamp("2024-01-02").date()
    assert df.iloc[1]["ret_adj"] == pytest.approx(0.1)
    assert df.iloc[1]["vendor"] == "alpha_vantage"


def test_finalize_price_frame_sorts_by_security_before_pct_change():
    raw = pd.DataFrame(
        {
            "security_id": ["US:B", "US:A", "US:A", "US:B"],
            "trade_date": ["2024-01-03", "2024-01-02", "2024-01-03", "2024-01-02"],
            "open_price": [2, 10, 11, 1],
            "high_price": [2, 10, 11, 1],
            "low_price": [2, 10, 11, 1],
            "close_price": [2, 10, 11, 1],
            "adj_close": [2, 10, 11, 1],
            "volume": [100, 100, 100, 100],
            "shares_out": [None, None, None, None],
            "vendor": ["unit"] * 4,
            "source_timestamp": [datetime(2024, 1, 4)] * 4,
        }
    )
    df = finalize_price_frame(raw)
    a = df[df["security_id"] == "US:A"].reset_index(drop=True)
    b = df[df["security_id"] == "US:B"].reset_index(drop=True)
    assert a.loc[1, "ret_adj"] == pytest.approx(0.1)
    assert b.loc[1, "ret_adj"] == 1.0
