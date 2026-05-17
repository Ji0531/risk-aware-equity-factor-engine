from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.execution.capacity import capacity_curve_from_observed_costs
from src.execution.cost_capacity_pipeline import run_cost_capacity_pipeline
from src.execution.transaction_costs import (
    infer_half_spread_bps,
    square_root_impact_cost_from_notional,
)


def _make_db(path: Path) -> None:
    con = duckdb.connect(str(path))
    con.execute(
        """
        CREATE TABLE prices_daily (
            security_id TEXT,
            trade_date DATE,
            open_price DOUBLE,
            high_price DOUBLE,
            low_price DOUBLE,
            close_price DOUBLE,
            adj_close DOUBLE,
            volume BIGINT,
            shares_out DOUBLE,
            ret_raw DOUBLE,
            ret_adj DOUBLE,
            dollar_volume DOUBLE,
            vendor TEXT,
            source_timestamp TIMESTAMP,
            PRIMARY KEY (security_id, trade_date)
        )
        """
    )
    con.execute(
        """
        CREATE TABLE executions (
            run_id TEXT,
            trade_date DATE,
            security_id TEXT,
            shares_traded DOUBLE,
            notional_traded DOUBLE,
            estimated_linear_cost DOUBLE,
            estimated_spread_cost DOUBLE,
            estimated_impact_cost DOUBLE,
            participation_rate DOUBLE,
            PRIMARY KEY (run_id, trade_date, security_id)
        )
        """
    )
    rows = []
    dates = pd.bdate_range("2020-01-01", periods=45)
    for sid, start_price, vol in [("US:A", 100.0, 2_000_000), ("US:B", 50.0, 1_000_000)]:
        price = start_price
        for i, dt in enumerate(dates):
            ret = 0.001 * np.sin(i / 3.0)
            price *= 1 + ret
            rows.append(
                {
                    "security_id": sid,
                    "trade_date": dt.date(),
                    "open_price": price,
                    "high_price": price,
                    "low_price": price,
                    "close_price": price,
                    "adj_close": price,
                    "volume": vol,
                    "shares_out": None,
                    "ret_raw": ret,
                    "ret_adj": ret,
                    "dollar_volume": price * vol,
                    "vendor": "unit_test",
                    "source_timestamp": pd.Timestamp(dt),
                }
            )
    con.register("prices_df", pd.DataFrame(rows))
    con.execute("INSERT INTO prices_daily SELECT * FROM prices_df")
    con.close()


def _make_backtest_artifacts(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    dates = pd.bdate_range("2020-01-20", periods=20)
    daily_rows = []
    for run_id, strategy, base_ret in [
        ("week4_equal_weight", "equal_weight", 0.0010),
        ("week4_rank_momentum_long_only", "rank_momentum_long_only", 0.0012),
    ]:
        for dt in dates:
            daily_rows.append(
                {
                    "run_id": run_id,
                    "strategy": strategy,
                    "date": dt.date(),
                    "gross_return": base_ret,
                    "linear_cost_return": 0.0,
                    "linear_net_return": base_ret,
                }
            )
    pd.DataFrame(daily_rows).to_csv(root / "baseline_daily_returns.csv", index=False)

    trades = pd.DataFrame(
        [
            {"run_id": "week4_equal_weight", "strategy": "equal_weight", "trade_date": "2020-01-21", "security_id": "US:A", "shares_traded": 100.0, "notional_traded": 10_000.0},
            {"run_id": "week4_equal_weight", "strategy": "equal_weight", "trade_date": "2020-01-21", "security_id": "US:B", "shares_traded": -100.0, "notional_traded": -5_000.0},
            {"run_id": "week4_rank_momentum_long_only", "strategy": "rank_momentum_long_only", "trade_date": "2020-01-28", "security_id": "US:A", "shares_traded": 200.0, "notional_traded": 20_000.0},
            {"run_id": "week4_rank_momentum_long_only", "strategy": "rank_momentum_long_only", "trade_date": "2020-01-28", "security_id": "US:B", "shares_traded": -150.0, "notional_traded": -7_500.0},
        ]
    )
    trades.to_csv(root / "baseline_trades.csv", index=False)

    pd.DataFrame(
        [
            {"run_id": "week4_equal_weight", "strategy": "equal_weight", "cost_tier": "gross", "annualized_return": 0.10},
            {"run_id": "week4_rank_momentum_long_only", "strategy": "rank_momentum_long_only", "cost_tier": "gross", "annualized_return": 0.12},
        ]
    ).to_csv(root / "baseline_metrics.csv", index=False)

    pd.DataFrame(
        [
            {"strategy": "equal_weight", "rebalance_date": "2020-01-21", "turnover": 0.10, "n_names": 2},
            {"strategy": "rank_momentum_long_only", "rebalance_date": "2020-01-28", "turnover": 0.20, "n_names": 2},
        ]
    ).to_csv(root / "baseline_constraint_diagnostics.csv", index=False)


def _make_config(path: Path) -> None:
    cfg = {
        "initial_aum": 10_000_000,
        "cost_tiers": {
            "linear": {"default_cost_bps": 5},
            "spread_proxy": {
                "liquidity_tiers": {
                    "high_dollar_volume_threshold": 100_000_000,
                    "medium_dollar_volume_threshold": 10_000_000,
                    "high_dollar_volume_bps": 1,
                    "medium_dollar_volume_bps": 5,
                    "low_dollar_volume_bps": 15,
                }
            },
            "square_root_impact": {
                "impact_coefficient": 0.10,
                "volatility_lookback_days": 5,
                "adv_lookback_days": 5,
                "default_daily_volatility": 0.02,
                "volatility_floor": 0.0025,
            },
        },
        "capacity": {
            "reference_aum": 10_000_000,
            "capacity_adjusted_aum": 100_000_000,
            "aum_grid": [1_000_000, 10_000_000, 100_000_000],
            "fee_bps_annual": 0,
            "buffer_bps_annual": 25,
            "practical_alpha_threshold_bps": 100,
        },
        "limits": {"adv_participation_cap": 0.05},
    }
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")


def test_cost_helpers_are_monotonic() -> None:
    half_spreads = infer_half_spread_bps(pd.Series([1_000_000_000, 50_000_000, 1_000_000]))
    assert list(half_spreads) == [1.0, 15.0, 15.0]

    impact_low = square_root_impact_cost_from_notional(
        pd.Series([10_000.0]), pd.Series([1_000_000.0]), pd.Series([0.02])
    ).iloc[0]
    impact_high = square_root_impact_cost_from_notional(
        pd.Series([40_000.0]), pd.Series([1_000_000.0]), pd.Series([0.02])
    ).iloc[0]
    assert impact_high > impact_low

    curve = capacity_curve_from_observed_costs(
        [1_000_000, 10_000_000, 100_000_000],
        reference_aum=10_000_000,
        gross_alpha_bps=500,
        linear_bps=10,
        spread_bps=20,
        impact_bps_at_reference_aum=30,
        buffer_bps=25,
    )
    assert curve.sort_values("aum")["net_alpha_bps"].is_monotonic_decreasing


def test_week5_cost_capacity_pipeline_outputs_required_tiers(tmp_path: Path) -> None:
    db_path = tmp_path / "research.duckdb"
    backtest_dir = tmp_path / "backtests"
    output_dir = tmp_path / "costs_capacity"
    config_path = tmp_path / "execution.yaml"
    _make_db(db_path)
    _make_backtest_artifacts(backtest_dir)
    _make_config(config_path)

    result = run_cost_capacity_pipeline(
        db_path=db_path,
        execution_config_path=config_path,
        backtest_dir=backtest_dir,
        output_dir=output_dir,
        persist=True,
    )

    assert result.trade_cost_rows == 4
    assert result.cost_metric_rows == 10
    assert result.capacity_rows == 6

    metrics = pd.read_csv(output_dir / "baseline_metrics_cost_tiers.csv")
    required_tiers = {"gross", "linear_net", "spread_net", "impact_net", "capacity_adjusted"}
    assert set(metrics["cost_tier"]) == required_tiers

    daily = pd.read_csv(output_dir / "baseline_daily_returns_costed.csv")
    assert (daily["spread_net_return"] <= daily["linear_net_return"] + 1e-15).all()
    assert (daily["impact_net_return"] <= daily["spread_net_return"] + 1e-15).all()

    trade_costs = pd.read_csv(output_dir / "trade_cost_estimates.csv")
    assert (trade_costs[["estimated_linear_cost", "estimated_spread_cost", "estimated_impact_cost"]] >= 0).all().all()
    assert trade_costs["run_id"].str.startswith("week5_").all()

    con = duckdb.connect(str(db_path))
    try:
        persisted = con.execute("SELECT COUNT(*) FROM executions WHERE run_id LIKE 'week5_%'").fetchone()[0]
    finally:
        con.close()
    assert persisted == 4
