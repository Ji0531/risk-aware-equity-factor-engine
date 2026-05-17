from datetime import date

import pytest

from src.data.point_in_time import FeatureTimestamp, assert_no_future_data


def test_backtest_leakage_guard_rejects_future_release_date():
    with pytest.raises(AssertionError):
        assert_no_future_data(
            [
                FeatureTimestamp(
                    security_id="SPY",
                    feature_name="macro_credit_spread",
                    rebalance_date=date(2024, 1, 31),
                    source_table="macro_observations_pti",
                    release_date=date(2024, 2, 1),
                )
            ]
        )
