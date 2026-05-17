from datetime import datetime

import pandas as pd

from src.data.audit import run_price_pit_audit, sample_price_feature_timestamps
from src.data.database import initialize_database
from src.data.ingest_prices import upsert_prices_daily


def test_run_price_pit_audit_persists_passed_rows(tmp_path):
    db = tmp_path / "research.duckdb"
    initialize_database(db, "sql/schema.sql")
    df = pd.DataFrame(
        {
            "security_id": ["US:AAPL", "US:AAPL", "US:MSFT", "US:MSFT"],
            "trade_date": pd.to_datetime(["2024-01-30", "2024-01-31", "2024-01-30", "2024-01-31"]).date,
            "open_price": [1, 2, 1, 2],
            "high_price": [1, 2, 1, 2],
            "low_price": [1, 2, 1, 2],
            "close_price": [1, 2, 1, 2],
            "adj_close": [1, 2, 1, 2],
            "volume": [100, 100, 100, 100],
            "shares_out": [None, None, None, None],
            "ret_raw": [None, 1.0, None, 1.0],
            "ret_adj": [None, 1.0, None, 1.0],
            "dollar_volume": [100, 200, 100, 200],
            "vendor": ["unit"] * 4,
            "source_timestamp": [datetime(2024, 1, 31, 23, 0)] * 4,
        }
    )
    upsert_prices_daily(df, db)
    records = sample_price_feature_timestamps(db, sample_dates=1, sample_securities=2)
    assert len(records) == 2
    summary = run_price_pit_audit(db, sample_dates=1, sample_securities=2, run_id="unit")
    assert summary.total_records == 2
    assert summary.failed_records == 0
