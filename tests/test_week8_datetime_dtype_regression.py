"""Regression tests for Week 8 datetime dtype normalization.

DuckDB/Arrow/CSV round-trips can produce datetime64[us] while pandas-native
objects often use datetime64[ns]. pandas.merge_asof requires exact dtype
matches, so regime joins must normalize both sides to datetime64[ns].
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.regime.exposure_policy import ExposurePolicyConfig, apply_rule_based_overlay
from src.regime.rule_based import attach_macro_features


def test_apply_rule_based_overlay_accepts_ns_left_and_us_policy_dates() -> None:
    dates = pd.bdate_range("2020-01-01", periods=4)
    returns = pd.DataFrame(
        {
            "date": dates.astype("datetime64[ns]"),
            "base_run_id": ["week5_equal_weight"] * 4,
            "strategy": ["equal_weight"] * 4,
            "cost_tier": ["gross"] * 4,
            "base_return": [0.01, -0.02, 0.005, 0.003],
        }
    )
    policy = pd.DataFrame(
        {
            "date": dates.astype("datetime64[us]"),
            "regime_state": ["normal", "stress", "normal", "normal"],
            "exposure_scale": [1.0, 0.7, 1.0, 1.0],
            "turnover_gate_multiplier": [1.0, 0.5, 1.0, 1.0],
            "rebalance_threshold_multiplier": [1.0, 2.0, 1.0, 1.0],
            "momentum_crash_filter_active": [False, False, False, False],
        }
    )

    out = apply_rule_based_overlay(returns, policy, ExposurePolicyConfig(scale_change_cost_bps=0.0))

    assert len(out) == 4
    assert str(out["date"].dtype) == "datetime64[ns]"
    assert np.isclose(out.loc[out["date"] == dates[1], "overlay_return"].iloc[0], -0.014)


def test_attach_macro_features_accepts_ns_market_and_us_release_dates() -> None:
    dates = pd.bdate_range("2020-01-01", periods=5)
    market = pd.DataFrame(
        {
            "date": dates.astype("datetime64[ns]"),
            "market_return": [0.0] * 5,
            "realized_vol_21d": [0.1] * 5,
            "market_drawdown": [0.0] * 5,
        }
    )
    macro = pd.DataFrame(
        {
            "series_id": ["VIXCLS", "VIXCLS"],
            "release_date": pd.Series([dates[1], dates[3]]).astype("datetime64[us]"),
            "value": [20.0, 40.0],
        }
    )

    out = attach_macro_features(market, macro)

    assert str(out["date"].dtype) == "datetime64[ns]"
    assert out.loc[0, "vix"] != out.loc[0, "vix"]  # no prior release
    assert out.loc[2, "vix"] == 20.0
    assert out.loc[4, "vix"] == 40.0
