from __future__ import annotations

import numpy as np
import pandas as pd

from src.risk.attribution import factor_attribution_full_sample
from src.risk.risk_pipeline import read_return_artifacts
from src.risk.var_es import rolling_historical_var_es, summarize_var_exceptions


def test_rolling_var_es_uses_prior_returns_for_exceptions() -> None:
    dates = pd.date_range("2020-01-01", periods=8, freq="D")
    returns = pd.Series([0.01, 0.0, -0.01, 0.02, -0.02, 0.01, 0.0, -0.20], index=dates)
    result = rolling_historical_var_es(returns, levels=(0.95,), window=5, min_periods=5)
    # The last day should be tested against the previous five observations, not
    # a window that includes its own -20% loss.
    assert bool(result.loc[dates[-1], "var_95_exception"])
    summary = summarize_var_exceptions(
        result.reset_index().rename(columns={"index": "date"}).assign(run_id="r", strategy="s", cost_tier="gross"),
        levels=(0.95,),
    )
    assert int(summary.loc[0, "exception_count"]) >= 1


def test_factor_attribution_recovers_market_beta() -> None:
    rng = np.random.default_rng(42)
    dates = pd.date_range("2021-01-01", periods=300, freq="B")
    mkt = pd.Series(rng.normal(0.0004, 0.01, len(dates)), index=dates)
    noise = pd.Series(rng.normal(0.0, 0.0002, len(dates)), index=dates)
    ret = 0.0001 + 1.5 * mkt + noise
    returns_long = pd.DataFrame(
        {
            "date": dates,
            "run_id": "run",
            "strategy": "strat",
            "cost_tier": "gross",
            "return": ret.to_numpy(),
        }
    )
    factors = pd.DataFrame(
        {
            "factor_date": dates,
            "mkt_rf": mkt.to_numpy(),
            "smb": 0.0,
            "hml": 0.0,
            "rmw": 0.0,
            "cma": 0.0,
            "mom": 0.0,
            "rf": 0.0,
        }
    )
    attribution = factor_attribution_full_sample(returns_long, factors, min_obs=100)
    assert len(attribution) == 1
    assert abs(float(attribution.loc[0, "beta_mkt_rf"]) - 1.5) < 0.05


def test_read_return_artifacts_prefers_week5_costed_tiers(tmp_path) -> None:
    cost_dir = tmp_path / "costs_capacity"
    opt_dir = tmp_path / "optimized"
    cost_dir.mkdir()
    opt_dir.mkdir()
    pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=2),
            "run_id": ["week5_equal_weight"] * 2,
            "strategy": ["equal_weight"] * 2,
            "gross_return": [0.01, 0.02],
            "linear_net_return": [0.009, 0.019],
            "spread_net_return": [0.008, 0.018],
            "impact_net_return": [0.007, 0.017],
            "capacity_adjusted_return": [0.006, 0.016],
        }
    ).to_csv(cost_dir / "baseline_daily_returns_costed.csv", index=False)
    pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=2),
            "run_id": ["week6_mvo"] * 2,
            "strategy": ["mvo"] * 2,
            "gross_return": [0.01, -0.01],
            "linear_net_return": [0.009, -0.011],
        }
    ).to_csv(opt_dir / "optimized_daily_returns.csv", index=False)
    out = read_return_artifacts(cost_dir=cost_dir, optimized_dir=opt_dir)
    assert set(out.loc[out["run_id"] == "week5_equal_weight", "cost_tier"]) == {
        "gross",
        "linear_net",
        "spread_net",
        "impact_net",
        "capacity_adjusted",
    }
    assert set(out.loc[out["run_id"] == "week6_mvo", "cost_tier"]) == {"gross", "linear_net"}
