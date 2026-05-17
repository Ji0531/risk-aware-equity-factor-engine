from __future__ import annotations

import numpy as np
import pandas as pd

from src.signals.diagnostics import (
    build_monthly_forward_returns,
    compute_ic_by_date,
    compute_quintile_spreads,
    compute_signal_correlations,
    compute_signal_turnover,
    run_signal_diagnostics,
    summarize_ic,
)


def _monthly_prices_and_signals(n_months: int = 18, n_names: int = 25):
    dates = pd.date_range("2020-01-31", periods=n_months, freq="ME")
    price_rows = []
    signal_rows = []
    for i in range(n_names):
        sid = f"US:{i:03d}"
        scores = np.linspace(-1, 1, n_names)[i]
        prices = 100 * np.cumprod(1 + 0.01 + scores * 0.002 + np.arange(n_months) * 0.00001)
        for dt, px in zip(dates, prices):
            price_rows.append({"security_id": sid, "trade_date": dt, "adj_close": px})
            signal_rows.append(
                {
                    "security_id": sid,
                    "signal_date": dt,
                    "momentum_z": scores,
                    "lowvol_z": -scores,
                    "liquidity_z": 0.1 * scores,
                    "value_z": np.nan,
                    "quality_z": np.nan,
                    "composite_score": scores,
                }
            )
    return pd.DataFrame(price_rows), pd.DataFrame(signal_rows)


def test_forward_returns_are_monthly_labels_not_signal_inputs():
    prices, _ = _monthly_prices_and_signals()
    fwd = build_monthly_forward_returns(prices, horizons_months=[1, 3])
    assert {"forward_return_1m", "forward_return_3m"}.issubset(fwd.columns)
    assert fwd["forward_return_1m"].notna().sum() > 0


def test_ic_summary_and_quintile_spread_detect_directional_signal():
    prices, signals = _monthly_prices_and_signals()
    fwd = build_monthly_forward_returns(prices, horizons_months=[1])
    panel = signals.merge(fwd, on=["security_id", "signal_date"], how="left")
    ic = compute_ic_by_date(panel, ["momentum_z", "lowvol_z"], horizons_months=[1])
    summary = summarize_ic(ic)
    mom_mean = summary.loc[summary["signal"] == "momentum_z", "rank_ic_mean"].iloc[0]
    lowvol_mean = summary.loc[summary["signal"] == "lowvol_z", "rank_ic_mean"].iloc[0]
    assert mom_mean > 0
    assert lowvol_mean < 0
    spreads = compute_quintile_spreads(panel, ["momentum_z"], horizons_months=[1], min_names=20)
    assert not spreads.empty
    assert spreads["top_minus_bottom"].mean() > 0


def test_correlations_turnover_and_runner_outputs(tmp_path):
    prices, signals = _monthly_prices_and_signals()
    corr = compute_signal_correlations(signals, ["momentum_z", "lowvol_z", "composite_score"])
    assert not corr.empty
    turnover = compute_signal_turnover(signals, ["momentum_z", "lowvol_z"])
    assert set(turnover["signal"]) == {"momentum_z", "lowvol_z"}
    result = run_signal_diagnostics(
        signals,
        prices,
        output_dir=tmp_path,
        signal_cols=["momentum_z", "lowvol_z", "liquidity_z", "composite_score"],
        horizons_months=[1],
        min_names_for_spread=20,
    )
    assert (tmp_path / "signal_ic_summary.csv").exists()
    assert (tmp_path / "quintile_spreads.csv").exists()
    assert not result.ic_summary.empty
