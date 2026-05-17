from __future__ import annotations

import pandas as pd

from src.backtest.validation import (
    build_chronological_blocks,
    moving_block_bootstrap_metrics,
    pbo_proxy_summary,
    subperiod_performance,
    transaction_cost_sensitivity,
)


def test_subperiod_performance_computes_rows():
    dates = pd.date_range("2020-01-01", periods=40, freq="D")
    returns = pd.DataFrame(
        {
            "date": dates,
            "run_id": "week5_demo",
            "strategy": "demo",
            "cost_tier": "gross",
            "variant": "base",
            "source_artifact": "unit",
            "validation_run_id": "demo",
            "daily_return": [0.001 + (0.0001 if i % 2 == 0 else -0.00005) for i in range(len(dates))],
        }
    )
    out = subperiod_performance(returns, {"all": ["2020-01-01", "2020-02-28"]})
    assert len(out) == 1
    assert out.loc[0, "positive_sharpe"]


def test_moving_block_bootstrap_is_deterministic():
    returns = pd.Series([0.001, -0.002, 0.003, 0.0, 0.002] * 20)
    a = moving_block_bootstrap_metrics(returns, n_bootstrap=20, block_size=5, seed=123)
    b = moving_block_bootstrap_metrics(returns, n_bootstrap=20, block_size=5, seed=123)
    assert not a.empty
    pd.testing.assert_frame_equal(a, b)


def test_pbo_proxy_summary_detects_candidates():
    dates = pd.date_range("2020-01-01", periods=160, freq="D")
    frames = []
    for name, ret in [("a", 0.001), ("b", 0.0005), ("c", -0.0001)]:
        frames.append(
            pd.DataFrame(
                {
                    "date": dates,
                    "run_id": name,
                    "strategy": name,
                    "cost_tier": "gross",
                    "variant": "base",
                    "source_artifact": "unit",
                    "validation_run_id": name,
                    "daily_return": [ret + (0.0001 if i % 2 == 0 else -0.00005) for i in range(len(dates))],
                }
            )
        )
    data = pd.concat(frames, ignore_index=True)
    out = pbo_proxy_summary(data, n_blocks=8, max_combinations=10)
    assert not out.empty
    assert out.loc[0, "n_candidates"] == 3


def test_chronological_blocks_respects_requested_count():
    df = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=20, freq="D")})
    out = build_chronological_blocks(df, n_blocks=5)
    assert out["validation_block"].nunique() == 5


def test_transaction_cost_sensitivity_reads_metrics(tmp_path):
    path = tmp_path / "baseline_metrics_cost_tiers.csv"
    pd.DataFrame(
        {
            "strategy": ["s", "s"],
            "cost_tier": ["gross", "capacity_adjusted"],
            "sharpe": [1.0, 0.9],
            "annualized_return": [0.10, 0.08],
        }
    ).to_csv(path, index=False)
    out = transaction_cost_sensitivity(tmp_path, 0.25)
    assert set(out["cost_tier"]) == {"gross", "capacity_adjusted"}
    assert out[out["cost_tier"] == "capacity_adjusted"]["passed"].iloc[0]
