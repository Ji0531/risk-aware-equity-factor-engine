from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import yaml

from src.backtest.wrds_portfolio_engine import _cap_and_normalize, run_wrds_portfolio_risk


def test_cap_and_normalize_respects_cap() -> None:
    raw = pd.Series([100.0, 1.0, 1.0, 1.0, 1.0], index=list("abcde"))
    out = _cap_and_normalize(raw, max_weight=0.5)
    assert abs(out.sum() - 1.0) < 1e-12
    assert out.max() <= 0.5 + 1e-12


def test_wrds_portfolio_risk_pipeline_writes_outputs(tmp_path: Path) -> None:
    db_path = tmp_path / "test.duckdb"
    con = duckdb.connect(str(db_path))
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
            composite_score DOUBLE
        )
        """
    )
    con.execute(
        """
        CREATE TABLE prices_daily (
            security_id TEXT,
            trade_date DATE,
            ret_adj DOUBLE,
            dollar_volume DOUBLE
        )
        """
    )
    con.execute(
        """
        CREATE TABLE pit_audit_log (
            run_id TEXT,
            source_table TEXT,
            feature_name TEXT,
            passed BOOLEAN
        )
        """
    )
    dates = pd.to_datetime(["2020-01-31", "2020-02-28", "2020-03-31", "2020-04-30"])
    signal_rows = []
    for d in dates:
        for i in range(8):
            signal_rows.append((f"CRSP:{i:06d}", d.date(), i, i / 10, 7 - i, -i / 10, i, i / 5))
    con.executemany("INSERT INTO factor_signals_monthly VALUES (?, ?, ?, ?, ?, ?, ?, ?)", signal_rows)
    price_rows = []
    for d in pd.date_range("2020-02-03", "2020-06-30", freq="B"):
        for i in range(8):
            price_rows.append((f"CRSP:{i:06d}", d.date(), 0.001 * (i + 1), 1_000_000.0))
    con.executemany("INSERT INTO prices_daily VALUES (?, ?, ?, ?)", price_rows)
    con.execute("INSERT INTO pit_audit_log VALUES ('v1.1_wrds', 'fundamentals_pti', 'fundamentals_pti', TRUE)")
    con.close()

    config = {
        "paths": {"db_path": str(db_path), "output_dir": str(tmp_path / "out"), "public_risk_dir": str(tmp_path / "missing")},
        "universe": {"security_prefix": "CRSP:%", "min_signal_date": "2020-01-01", "min_names_per_rebalance": 4, "max_names_per_strategy": 8},
        "portfolio": {
            "max_weight": 0.25,
            "strategies": [
                {"name": "wrds_equal_weight", "signal": None, "weighting": "equal"},
                {"name": "wrds_rank_composite_long_only", "signal": "composite_score", "weighting": "rank"},
            ],
        },
        "costs": {
            "linear_bps_per_one_way_turnover": 2.0,
            "spread_bps_per_one_way_turnover": 7.5,
            "impact_bps_per_one_way_turnover": 3.0,
            "capacity_bps_per_one_way_turnover": 12.5,
        },
        "risk": {"annualization_factor": 252, "var_levels": [0.95, 0.99]},
        "acceptance": {"min_metric_rows": 5, "require_cost_tiers": ["gross", "linear_net"], "min_wrds_signal_rows": 10},
    }
    config_path = tmp_path / "wrds_portfolio.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    result = run_wrds_portfolio_risk(config_path)
    out = tmp_path / "out"
    assert result["metric_rows"] >= 10
    assert (out / "wrds_portfolio_metrics.csv").exists()
    assert (out / "wrds_portfolio_acceptance_summary.csv").exists()
    assert (out / "wrds_portfolio_report.md").exists()
    acceptance = pd.read_csv(out / "wrds_portfolio_acceptance_summary.csv")
    assert acceptance["passed"].all()
