from datetime import date, datetime

import pytest

from src.data.point_in_time import FeatureTimestamp, assert_no_future_data


def test_pit_alignment_passes_when_source_timestamp_is_not_future():
    records = [
        FeatureTimestamp(
            security_id="AAPL",
            feature_name="momentum_12_1",
            rebalance_date=date(2024, 1, 31),
            source_table="prices_daily",
            source_date=date(2024, 1, 30),
            source_timestamp=datetime(2024, 1, 30, 23, 59),
        )
    ]
    assert_no_future_data(records)


def test_pit_alignment_fails_when_source_timestamp_is_future():
    records = [
        FeatureTimestamp(
            security_id="AAPL",
            feature_name="book_to_market",
            rebalance_date=date(2024, 1, 31),
            source_table="fundamentals_pti",
            filing_date=date(2024, 2, 15),
        )
    ]
    with pytest.raises(AssertionError):
        assert_no_future_data(records)
