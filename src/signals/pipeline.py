"""Week 3 signal engine pipeline.

The MVP signal engine uses only price/volume features that are available by the
rebalance date: 12-1 momentum, low volatility, and liquidity. Value and quality
remain explicitly deferred until point-in-time fundamentals are loaded through
WRDS/Compustat or SEC filing-date anchored data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from src.data.database import connect
from src.signals.composite import weighted_composite
from src.signals.diagnostics import SignalDiagnosticsResult, run_signal_diagnostics, select_month_end_rows
from src.signals.liquidity import compute_liquidity_signal
from src.signals.lowvol import compute_lowvol_signal
from src.signals.momentum import compute_momentum_12_1
from src.signals.preprocess import preprocess_component


PRICE_RAW_TO_Z = {
    "momentum_12_1": "momentum_z",
    "lowvol": "lowvol_z",
    "liquidity": "liquidity_z",
}
CANONICAL_SIGNAL_COLUMNS = [
    "security_id",
    "signal_date",
    "value_z",
    "momentum_z",
    "quality_z",
    "lowvol_z",
    "liquidity_z",
    "composite_score",
    "source_max_timestamp",
]


@dataclass(frozen=True)
class SignalPipelineResult:
    rows_written: int
    n_signal_rows: int
    n_signal_dates: int
    n_securities: int
    output_dir: Path
    diagnostics: SignalDiagnosticsResult | None


def load_signal_config(config_path: str | Path = "configs/signals.yaml") -> dict[str, Any]:
    """Load signal YAML configuration."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Signal config not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    return config


def read_prices_daily(db_path: str | Path) -> pd.DataFrame:
    """Read canonical daily prices from DuckDB."""
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT
                security_id,
                trade_date,
                adj_close,
                ret_adj,
                dollar_volume,
                source_timestamp
            FROM prices_daily
            ORDER BY security_id, trade_date
            """
        ).fetchdf()
    finally:
        con.close()
    if df.empty:
        raise RuntimeError("prices_daily is empty. Run Week 2 data pipeline before Week 3 signals.")
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df


def read_security_master_for_signals(db_path: str | Path) -> pd.DataFrame:
    """Read sector metadata needed for sector-neutral preprocessing."""
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT
                security_id,
                ticker,
                COALESCE(gics_sector, sector, 'Unknown') AS sector
            FROM security_master
            ORDER BY security_id
            """
        ).fetchdf()
    finally:
        con.close()
    return df


def compute_raw_price_signals(prices: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Compute raw daily price/volume signal values before preprocessing."""
    components = config.get("components", {})
    frames: list[pd.DataFrame] = []

    momentum_cfg = components.get("momentum_12_1", {})
    if momentum_cfg.get("enabled", True):
        frames.append(
            compute_momentum_12_1(
                prices,
                lookback_days=int(momentum_cfg.get("daily_approx_lookback_days", 252)),
                skip_days=int(momentum_cfg.get("daily_approx_skip_days", 21)),
            )
        )

    lowvol_cfg = components.get("lowvol", {})
    if lowvol_cfg.get("enabled", True):
        frames.append(
            compute_lowvol_signal(
                prices,
                lookback_days=int(lowvol_cfg.get("lookback_days", 126)),
                annualization=int(lowvol_cfg.get("annualization", 252)),
            )
        )

    liquidity_cfg = components.get("liquidity", {})
    if liquidity_cfg.get("enabled", True):
        frames.append(
            compute_liquidity_signal(
                prices,
                lookback_days=int(liquidity_cfg.get("lookback_days", 63)),
            )
        )

    if not frames:
        raise RuntimeError("No enabled price/volume signal components in config.")

    out = frames[0]
    for frame in frames[1:]:
        out = out.merge(frame, on=["security_id", "trade_date"], how="outer")
    out["trade_date"] = pd.to_datetime(out["trade_date"])
    return out.sort_values(["security_id", "trade_date"])


def monthly_signal_candidates(
    raw_signals: pd.DataFrame,
    security_master: pd.DataFrame,
) -> pd.DataFrame:
    """Keep month-end raw signal observations and attach sector metadata."""
    month_end = select_month_end_rows(raw_signals, "trade_date")
    month_end = month_end.rename(columns={"trade_date": "signal_date"}).copy()
    month_end["signal_date"] = pd.to_datetime(month_end["signal_date"])
    if not security_master.empty:
        month_end = month_end.merge(
            security_master[["security_id", "ticker", "sector"]],
            on="security_id",
            how="left",
        )
    else:
        month_end["ticker"] = None
        month_end["sector"] = "Unknown"
    month_end["sector"] = month_end["sector"].fillna("Unknown")
    return month_end.sort_values(["signal_date", "security_id"])


def _component_weights_from_config(config: dict[str, Any]) -> dict[str, float]:
    components = config.get("components", {})
    weights: dict[str, float] = {}
    mapping = {
        "momentum_12_1": "momentum_z",
        "lowvol": "lowvol_z",
        "liquidity": "liquidity_z",
        "value": "value_z",
        "quality": "quality_z",
    }
    for config_key, col in mapping.items():
        cfg = components.get(config_key, {})
        if cfg.get("enabled", False):
            weights[col] = float(cfg.get("weight", cfg.get("weight_when_enabled", 0.0)))
    if not weights:
        raise RuntimeError("No enabled signal components with weights found in config.")
    return weights


def preprocess_monthly_signals(monthly_raw: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Create z-scored, sector-aware monthly signals and composite scores."""
    if monthly_raw.empty:
        raise RuntimeError("No monthly raw signals available. Check price coverage and lookback windows.")
    preprocessing = config.get("preprocessing", {})
    winsorize = preprocessing.get("winsorize_quantiles", [0.01, 0.99])
    lower_q, upper_q = float(winsorize[0]), float(winsorize[1])
    neutralize_sector = bool(preprocessing.get("neutralize", {}).get("sector", True))
    min_sector = int(preprocessing.get("minimum_names_per_sector", 2))
    min_components = int(preprocessing.get("minimum_non_missing_components", 2))

    out = monthly_raw.copy()
    for raw_col, z_col in PRICE_RAW_TO_Z.items():
        if raw_col in out.columns:
            out = preprocess_component(
                out,
                raw_col=raw_col,
                output_col=z_col,
                lower_q=lower_q,
                upper_q=upper_q,
                neutralize_sector=neutralize_sector,
                minimum_names_per_sector=min_sector,
            )

    # Explicitly defer fundamentals-driven signals unless a later WRDS/SEC module fills them.
    if "value_z" not in out.columns:
        out["value_z"] = pd.NA
    if "quality_z" not in out.columns:
        out["quality_z"] = pd.NA

    weights = _component_weights_from_config(config)
    available_weights = {col: weight for col, weight in weights.items() if col in out.columns}
    out["composite_score"] = weighted_composite(
        out,
        available_weights,
        min_non_missing=min_components,
    )
    out["source_max_timestamp"] = pd.to_datetime(out["signal_date"]) + timedelta(hours=23, minutes=59, seconds=59)

    for col in CANONICAL_SIGNAL_COLUMNS:
        if col not in out.columns:
            out[col] = pd.NA
    return out.sort_values(["signal_date", "security_id"])


def upsert_factor_signals_monthly(signals: pd.DataFrame, db_path: str | Path) -> int:
    """Insert or replace monthly signals into DuckDB."""
    if signals.empty:
        return 0
    df = signals[CANONICAL_SIGNAL_COLUMNS].copy()
    df["signal_date"] = pd.to_datetime(df["signal_date"]).dt.date
    con = connect(db_path)
    try:
        con.register("factor_signal_updates", df)
        con.execute(
            """
            INSERT OR REPLACE INTO factor_signals_monthly (
                security_id, signal_date, value_z, momentum_z, quality_z, lowvol_z,
                liquidity_z, composite_score, source_max_timestamp
            )
            SELECT
                security_id,
                signal_date,
                CAST(value_z AS DOUBLE),
                CAST(momentum_z AS DOUBLE),
                CAST(quality_z AS DOUBLE),
                CAST(lowvol_z AS DOUBLE),
                CAST(liquidity_z AS DOUBLE),
                CAST(composite_score AS DOUBLE),
                source_max_timestamp
            FROM factor_signal_updates
            """
        )
    finally:
        con.close()
    return int(len(df))


def read_factor_signals_monthly(db_path: str | Path) -> pd.DataFrame:
    """Read persisted monthly factor signals."""
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT *
            FROM factor_signals_monthly
            ORDER BY signal_date, security_id
            """
        ).fetchdf()
    finally:
        con.close()
    if not df.empty:
        df["signal_date"] = pd.to_datetime(df["signal_date"])
    return df


def build_price_signal_frame(db_path: str | Path, config: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build but do not persist monthly signal frame from prices_daily."""
    prices = read_prices_daily(db_path)
    security_master = read_security_master_for_signals(db_path)
    raw = compute_raw_price_signals(prices, config)
    monthly_raw = monthly_signal_candidates(raw, security_master)
    signals = preprocess_monthly_signals(monthly_raw, config)
    return signals, prices


def run_week3_signal_pipeline(
    *,
    db_path: str | Path = "data/processed/research.duckdb",
    config_path: str | Path = "configs/signals.yaml",
    output_dir: str | Path = "data/processed/signals",
    persist: bool = True,
    diagnostics: bool = True,
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
) -> SignalPipelineResult:
    """Build monthly signals, persist them, and run diagnostics."""
    config = load_signal_config(config_path)
    signals, prices = build_price_signal_frame(db_path, config)
    rows_written = upsert_factor_signals_monthly(signals, db_path) if persist else 0

    diag_result = None
    if diagnostics:
        diagnostic_cols = [
            "momentum_z",
            "lowvol_z",
            "liquidity_z",
            "value_z",
            "quality_z",
            "composite_score",
        ]
        diag_result = run_signal_diagnostics(
            signals[CANONICAL_SIGNAL_COLUMNS],
            prices,
            output_dir=output_dir,
            signal_cols=diagnostic_cols,
            horizons_months=horizons_months,
        )

    return SignalPipelineResult(
        rows_written=rows_written,
        n_signal_rows=int(len(signals)),
        n_signal_dates=int(signals["signal_date"].nunique()),
        n_securities=int(signals["security_id"].nunique()),
        output_dir=Path(output_dir),
        diagnostics=diag_result,
    )
