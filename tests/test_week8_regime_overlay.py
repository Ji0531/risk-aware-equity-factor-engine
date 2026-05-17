"""Week 8 regime overlay tests."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.regime.exposure_policy import (
    ExposurePolicyConfig,
    apply_rule_based_overlay,
    build_exposure_policy,
    build_regime_ablation,
    compute_overlay_metrics,
    returns_artifacts_to_long,
)
from src.regime.hmm import hmm_disabled_report
from src.regime.rule_based import (
    RegimeRuleConfig,
    attach_macro_features,
    build_market_proxy_from_prices,
    classify_rule_based_regimes,
    summarize_regime_states,
)


def _synthetic_prices() -> pd.DataFrame:
    dates = pd.bdate_range("2020-01-01", periods=360)
    ret = pd.Series(0.001, index=dates)
    ret.iloc[260:280] = -0.04
    ret.iloc[280:300] = 0.03
    rows = []
    for security_id in ["A", "B"]:
        rows.extend({"trade_date": d, "security_id": security_id, "ret_adj": float(r)} for d, r in ret.items())
    return pd.DataFrame(rows)


def test_market_proxy_uses_prior_returns_for_drawdown_and_volatility() -> None:
    prices = _synthetic_prices()
    market = build_market_proxy_from_prices(prices)

    assert {"date", "market_return", "realized_vol_21d", "market_drawdown"}.issubset(market.columns)
    assert market.loc[0, "market_drawdown"] == 0.0
    assert market.loc[0, "realized_vol_21d"] != market.loc[0, "realized_vol_21d"]  # NaN early window
    assert market["market_drawdown"].min() < -0.1


def test_macro_attachment_uses_release_date_asof() -> None:
    market = build_market_proxy_from_prices(_synthetic_prices()).head(10)
    macro = pd.DataFrame(
        {
            "series_id": ["VIXCLS", "VIXCLS"],
            "release_date": [market["date"].iloc[2], market["date"].iloc[6]],
            "value": [20.0, 40.0],
        }
    )
    attached = attach_macro_features(market, macro)

    assert attached.loc[0, "vix"] != attached.loc[0, "vix"]  # no release yet
    assert attached.loc[3, "vix"] == 20.0
    assert attached.loc[7, "vix"] == 40.0


def test_rule_based_regime_classifies_stress_and_momentum_crash_state() -> None:
    market = build_market_proxy_from_prices(_synthetic_prices())
    cfg = RegimeRuleConfig(
        min_history_days=60,
        stress_drawdown_threshold=-0.10,
        elevated_drawdown_threshold=-0.05,
        momentum_crash_drawdown_threshold=-0.10,
        momentum_crash_rebound_21d_threshold=0.02,
    )
    regimes = classify_rule_based_regimes(market, cfg)
    states = set(regimes["regime_state"].astype(str))

    assert "stress" in states or "momentum_crash_risk" in states
    summary = summarize_regime_states(regimes)
    assert "n_days" in summary.columns
    assert int(summary["n_days"].sum()) == len(regimes)


def test_exposure_policy_scales_down_stress_and_turnover_gate() -> None:
    regimes = pd.DataFrame(
        {
            "date": pd.bdate_range("2020-01-01", periods=3),
            "regime_state": ["normal", "elevated_risk", "stress"],
            "stress_score": [0, 1, 2],
            "elevated_score": [0, 1, 2],
            "momentum_crash_filter_active": [False, False, False],
        }
    )
    policy = build_exposure_policy(regimes, ExposurePolicyConfig())

    assert policy.loc[0, "exposure_scale"] == 1.0
    assert policy.loc[1, "exposure_scale"] < policy.loc[0, "exposure_scale"]
    assert policy.loc[2, "turnover_gate_multiplier"] < policy.loc[0, "turnover_gate_multiplier"]
    assert policy.loc[2, "rebalance_threshold_multiplier"] > policy.loc[0, "rebalance_threshold_multiplier"]


def test_returns_artifacts_to_long_and_overlay_reduces_stress_day_loss() -> None:
    dates = pd.bdate_range("2020-01-01", periods=3)
    baseline = pd.DataFrame(
        {
            "date": dates,
            "run_id": ["week5_rank_momentum_long_only"] * 3,
            "strategy": ["rank_momentum_long_only"] * 3,
            "gross_return": [0.01, -0.10, 0.02],
        }
    )
    returns = returns_artifacts_to_long(baseline_costed=baseline)
    policy = pd.DataFrame(
        {
            "date": dates,
            "regime_state": ["normal", "stress", "normal"],
            "exposure_scale": [1.0, 0.5, 1.0],
            "turnover_gate_multiplier": [1.0, 0.5, 1.0],
            "rebalance_threshold_multiplier": [1.0, 2.0, 1.0],
            "momentum_crash_filter_active": [False, False, False],
        }
    )
    overlay = apply_rule_based_overlay(returns, policy, ExposurePolicyConfig(scale_change_cost_bps=1.0))
    stress = overlay.loc[overlay["date"] == dates[1]].iloc[0]

    assert set(returns["cost_tier"]) == {"gross"}
    assert stress["overlay_return"] > stress["base_return"]
    assert stress["overlay_return"] < 0


def test_overlay_metrics_and_ablation_flag_failed_overlay_when_downside_not_improved() -> None:
    dates = pd.bdate_range("2020-01-01", periods=300)
    overlay = pd.DataFrame(
        {
            "date": dates,
            "base_run_id": "week5_equal_weight",
            "overlay_run_id": "week8_equal_weight_gross_rule_based_overlay",
            "strategy": "equal_weight",
            "cost_tier": "gross",
            "base_return": np.repeat(0.001, len(dates)),
            "overlay_return": np.repeat(0.0009, len(dates)),
            "effective_exposure_scale": 1.0,
            "exposure_scale_change_abs": 0.0,
            "overlay_scale_change_cost_return": 0.0,
            "regime_state": "normal",
            "momentum_crash_filter_active": False,
        }
    )
    metrics = compute_overlay_metrics(overlay)
    ablation = build_regime_ablation(metrics, ExposurePolicyConfig(require_downside_improvement=True))

    assert set(metrics["variant"]) == {"base", "rule_based_overlay"}
    assert len(ablation) == 1
    assert not bool(ablation.loc[0, "passed"])
    assert "document" in ablation.loc[0, "interpretation"]


def test_hmm_disabled_report_documents_no_alpha_timing() -> None:
    report = hmm_disabled_report()
    assert not bool(report.loc[0, "hmm_enabled"])
    assert not bool(report.loc[0, "use_as_alpha_model"])


def test_apply_overlay_normalizes_datetime64_us_and_ns_merge_keys() -> None:
    """Regression test for pandas merge_asof dtype('<M8[ns]') vs dtype('<M8[us]')."""
    dates_ns = pd.bdate_range("2020-01-01", periods=4).astype("datetime64[ns]")
    dates_us = pd.bdate_range("2020-01-01", periods=4).astype("datetime64[us]")
    returns = pd.DataFrame(
        {
            "date": dates_ns,
            "base_run_id": ["week5_equal_weight"] * 4,
            "strategy": ["equal_weight"] * 4,
            "cost_tier": ["gross"] * 4,
            "base_return": [0.01, -0.02, 0.005, 0.001],
            "source_artifact": ["unit_test"] * 4,
        }
    )
    policy = pd.DataFrame(
        {
            "date": dates_us,
            "regime_state": ["normal", "stress", "stress", "normal"],
            "exposure_scale": [1.0, 0.7, 0.7, 1.0],
            "turnover_gate_multiplier": [1.0, 0.5, 0.5, 1.0],
            "rebalance_threshold_multiplier": [1.0, 2.0, 2.0, 1.0],
            "momentum_crash_filter_active": [False, False, False, False],
        }
    )

    assert str(returns["date"].dtype) != str(policy["date"].dtype)
    overlay = apply_rule_based_overlay(returns, policy, ExposurePolicyConfig(scale_change_cost_bps=0.0))

    assert str(overlay["date"].dtype) == "datetime64[ns]"
    assert len(overlay) == 4
    assert overlay.loc[1, "overlay_return"] == overlay.loc[1, "base_return"] * 0.7


def test_macro_attachment_normalizes_datetime64_us_release_dates() -> None:
    market = build_market_proxy_from_prices(_synthetic_prices()).head(10)
    market["date"] = market["date"].astype("datetime64[ns]")
    macro = pd.DataFrame(
        {
            "series_id": ["VIXCLS", "VIXCLS"],
            "release_date": pd.Series([market["date"].iloc[2], market["date"].iloc[6]]).astype("datetime64[us]"),
            "value": [20.0, 40.0],
        }
    )

    attached = attach_macro_features(market, macro)

    assert str(attached["date"].dtype) == "datetime64[ns]"
    assert attached.loc[3, "vix"] == 20.0
    assert attached.loc[7, "vix"] == 40.0
