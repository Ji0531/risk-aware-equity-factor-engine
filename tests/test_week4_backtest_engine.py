from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src.backtest.engine import BaselineBacktestConfig, run_baseline_backtests
from src.portfolio.baseline import StrategySpec


def _make_test_db(path: Path) -> None:
    con = duckdb.connect(str(path))
    con.execute(
        """
        CREATE TABLE security_master (
            security_id TEXT,
            ticker TEXT,
            gics_sector TEXT
        )
        """
    )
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
            dollar_volume DOUBLE
        )
        """
    )
    con.execute(
        """
        CREATE TABLE factor_signals_monthly (
            security_id TEXT,
            signal_date DATE,
            value_z DOUBLE,
            momentum_z DOUBLE,
            quality_z DOUBLE,
            lowvol_z DOUBLE,
            liquidity_z DOUBLE,
            composite_score DOUBLE,
            source_max_timestamp TIMESTAMP
        )
        """
    )
    con.execute(
        """
        CREATE TABLE portfolio_weights (
            run_id TEXT,
            rebalance_date DATE,
            security_id TEXT,
            pretrade_weight DOUBLE,
            target_weight DOUBLE,
            posttrade_weight DOUBLE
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
            participation_rate DOUBLE
        )
        """
    )
    con.execute(
        """
        CREATE TABLE risk_snapshot (
            run_id TEXT,
            asof_date DATE,
            ex_ante_vol DOUBLE,
            var_95 DOUBLE,
            var_99 DOUBLE,
            es_95 DOUBLE,
            es_99 DOUBLE,
            gross_exposure DOUBLE,
            net_exposure DOUBLE,
            turnover_1m DOUBLE,
            max_drawdown DOUBLE,
            beta DOUBLE,
            tracking_error DOUBLE
        )
        """
    )

    names = [f"US:{i:02d}" for i in range(40)]
    sm = pd.DataFrame({"security_id": names, "ticker": [f"T{i:02d}" for i in range(40)], "gics_sector": "Test"})
    con.register("sm", sm)
    con.execute("INSERT INTO security_master SELECT * FROM sm")

    dates = pd.bdate_range("2020-01-01", "2020-06-30")
    price_rows = []
    for j, sid in enumerate(names):
        base = 100 + j
        returns = np.full(len(dates), 0.001 + j * 0.00001)
        returns[0] = np.nan
        prices = base * np.cumprod(np.nan_to_num(1 + returns, nan=1.0))
        for date, ret, px in zip(dates, returns, prices):
            price_rows.append(
                {
                    "security_id": sid,
                    "trade_date": date.date(),
                    "open_price": px,
                    "high_price": px,
                    "low_price": px,
                    "close_price": px,
                    "adj_close": px,
                    "volume": 1_000_000,
                    "shares_out": None,
                    "ret_raw": ret,
                    "ret_adj": ret,
                    "dollar_volume": px * 1_000_000,
                }
            )
    prices_df = pd.DataFrame(price_rows)
    con.register("prices_df", prices_df)
    con.execute("INSERT INTO prices_daily SELECT * FROM prices_df")

    signal_dates = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31", "2020-04-30", "2020-05-29"])
    signal_rows = []
    for sd in signal_dates:
        for j, sid in enumerate(names):
            signal_rows.append(
                {
                    "security_id": sid,
                    "signal_date": sd.date(),
                    "value_z": None,
                    "momentum_z": float(j),
                    "quality_z": None,
                    "lowvol_z": float(-j),
                    "liquidity_z": 0.0,
                    "composite_score": float(j),
                    "source_max_timestamp": pd.Timestamp(sd) + pd.Timedelta(hours=23),
                }
            )
    signals_df = pd.DataFrame(signal_rows)
    con.register("signals_df", signals_df)
    con.execute("INSERT INTO factor_signals_monthly SELECT * FROM signals_df")
    con.close()


def test_run_baseline_backtests_produces_outputs_and_persists(tmp_path: Path) -> None:
    db_path = tmp_path / "test.duckdb"
    out_dir = tmp_path / "backtests"
    _make_test_db(db_path)
    specs = [
        StrategySpec(name="equal_weight", strategy_type="equal_weight", max_weight=0.04),
        StrategySpec(name="rank_momentum_long_only", strategy_type="rank_weight_long_only", signal="momentum_z", max_weight=0.04),
    ]
    result = run_baseline_backtests(
        db_path=db_path,
        strategy_specs=specs,
        config=BaselineBacktestConfig(starting_value=1_000_000, linear_cost_bps=5.0, run_id_prefix="testw4"),
        output_dir=out_dir,
        persist=True,
    )
    assert not result.daily_returns.empty
    assert set(result.metrics["cost_tier"]) == {"gross", "linear_net"}
    assert (out_dir / "baseline_metrics.csv").exists()
    assert (out_dir / "baseline_cumulative_wealth.csv").exists()

    con = duckdb.connect(str(db_path))
    weights = con.execute("SELECT run_id, rebalance_date, SUM(target_weight) AS total FROM portfolio_weights GROUP BY 1,2").fetchdf()
    assert not weights.empty
    assert (weights["total"].round(10) == 1.0).all()
    assert con.execute("SELECT COUNT(*) FROM executions").fetchone()[0] > 0
    assert con.execute("SELECT COUNT(*) FROM risk_snapshot").fetchone()[0] > 0
    con.close()
