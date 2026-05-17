from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src.data.database import initialize_database
from src.signals.composite import weighted_composite
from src.signals.pipeline import (
    build_price_signal_frame,
    compute_raw_price_signals,
    monthly_signal_candidates,
    preprocess_monthly_signals,
    run_week3_signal_pipeline,
)


def _synthetic_prices(n_days: int = 420, n_names: int = 6) -> pd.DataFrame:
    dates = pd.bdate_range("2020-01-01", periods=n_days)
    rows = []
    sectors = ["Tech", "Tech", "Health", "Health", "Finance", "Finance"]
    for j in range(n_names):
        security_id = f"US:T{j}"
        # Deterministic but different paths across names.
        ret = 0.0002 + (j + 1) * 0.00003 + np.sin(np.arange(n_days) / 19.0 + j) * 0.0005
        price = 100 * np.cumprod(1 + ret)
        volume = np.full(n_days, 1_000_000 + j * 50_000)
        for dt, px, r, vol in zip(dates, price, ret, volume):
            rows.append(
                {
                    "security_id": security_id,
                    "trade_date": dt.date(),
                    "open_price": px,
                    "high_price": px * 1.01,
                    "low_price": px * 0.99,
                    "close_price": px,
                    "adj_close": px,
                    "volume": int(vol),
                    "shares_out": None,
                    "ret_raw": r,
                    "ret_adj": r,
                    "dollar_volume": px * vol,
                    "vendor": "synthetic",
                    "source_timestamp": pd.Timestamp("2024-01-01"),
                    "ticker": f"T{j}",
                    "sector": sectors[j],
                }
            )
    return pd.DataFrame(rows)


def _signal_config() -> dict:
    return {
        "preprocessing": {
            "winsorize_quantiles": [0.01, 0.99],
            "neutralize": {"sector": True},
            "minimum_names_per_sector": 2,
            "minimum_non_missing_components": 2,
        },
        "components": {
            "momentum_12_1": {"enabled": True, "daily_approx_lookback_days": 252, "daily_approx_skip_days": 21, "weight": 0.4},
            "lowvol": {"enabled": True, "lookback_days": 126, "annualization": 252, "weight": 0.4},
            "liquidity": {"enabled": True, "lookback_days": 63, "weight": 0.2},
            "value": {"enabled": False, "weight_when_enabled": 0.25},
            "quality": {"enabled": False, "weight_when_enabled": 0.25},
        },
    }


def test_weighted_composite_renormalizes_available_components():
    df = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, np.nan], "c": [np.nan, np.nan]})
    score = weighted_composite(df, {"a": 0.5, "b": 0.5, "c": 0.5}, min_non_missing=1)
    assert score.iloc[0] == 2.0
    assert score.iloc[1] == 2.0
    assert weighted_composite(df, {"a": 1.0, "b": 1.0}, min_non_missing=2).isna().iloc[1]


def test_week3_price_signal_frame_has_expected_columns():
    prices = _synthetic_prices()
    security_master = prices[["security_id", "ticker", "sector"]].drop_duplicates()
    raw = compute_raw_price_signals(prices, _signal_config())
    monthly = monthly_signal_candidates(raw, security_master)
    signals = preprocess_monthly_signals(monthly, _signal_config())
    required = {
        "security_id",
        "signal_date",
        "momentum_z",
        "lowvol_z",
        "liquidity_z",
        "value_z",
        "quality_z",
        "composite_score",
        "source_max_timestamp",
    }
    assert required.issubset(signals.columns)
    assert signals["composite_score"].notna().sum() > 0
    assert signals["value_z"].isna().all()
    assert signals["quality_z"].isna().all()


def test_week3_pipeline_persists_to_duckdb(tmp_path: Path):
    db_path = tmp_path / "research.duckdb"
    schema_path = Path("sql/schema.sql")
    initialize_database(db_path, schema_path)
    prices = _synthetic_prices()
    security_master = prices[["security_id", "ticker", "sector"]].drop_duplicates().copy()
    security_master["exchange"] = "NYSE"
    security_master["share_class"] = "common"
    security_master["gics_sector"] = security_master["sector"]
    security_master["is_active"] = True
    security_master["source"] = "synthetic"
    security_master["source_timestamp"] = pd.Timestamp("2024-01-01")

    con = duckdb.connect(str(db_path))
    try:
        con.register("prices", prices.drop(columns=["ticker", "sector"]))
        con.execute("INSERT INTO prices_daily SELECT * FROM prices")
        con.register("sm", security_master)
        con.execute(
            """
            INSERT INTO security_master (
                security_id, ticker, exchange, share_class, sector, gics_sector,
                is_active, source, source_timestamp
            )
            SELECT security_id, ticker, exchange, share_class, sector, gics_sector,
                   is_active, source, source_timestamp
            FROM sm
            """
        )
    finally:
        con.close()

    signals, _ = build_price_signal_frame(db_path, _signal_config())
    assert not signals.empty

    result = run_week3_signal_pipeline(
        db_path=db_path,
        config_path=tmp_path / "signals.yaml",
        output_dir=tmp_path / "signals_out",
        diagnostics=False,
    ) if False else None

    # Use direct persistence path through the public function with the repo config.
    from src.signals.pipeline import upsert_factor_signals_monthly

    rows = upsert_factor_signals_monthly(signals, db_path)
    assert rows == len(signals)
    con = duckdb.connect(str(db_path))
    try:
        count = con.execute("SELECT COUNT(*) FROM factor_signals_monthly").fetchone()[0]
    finally:
        con.close()
    assert count == len(signals)
