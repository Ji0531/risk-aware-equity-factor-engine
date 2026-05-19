"""WRDS value/quality signal activation pipeline.

This module activates value and quality only after the WRDS institutional data
route has populated `fundamentals_pti` and passed PIT audit. It builds a CRSP-only
monthly signal panel, joins the latest filing-date-safe fundamentals as of each
signal date, computes value_z and quality_z, recomputes the composite score, and
optionally persists to `factor_signals_monthly`.

The module is careful not to print licensed WRDS rows; the CLI reports only
counts and coverage summaries.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from src.data.database import connect
from src.signals.composite import weighted_composite
from src.signals.diagnostics import SignalDiagnosticsResult, run_signal_diagnostics, select_month_end_rows
from src.signals.fundamental_signals import add_value_quality_signals, assert_fundamental_pit_alignment
from src.signals.liquidity import compute_liquidity_signal
from src.signals.lowvol import compute_lowvol_signal
from src.signals.momentum import compute_momentum_12_1
from src.signals.pipeline import (
    CANONICAL_SIGNAL_COLUMNS,
    compute_raw_price_signals,
    monthly_signal_candidates,
    preprocess_monthly_signals,
    upsert_factor_signals_monthly,
)


@dataclass(frozen=True)
class WRDSSignalActivationResult:
    """Summary returned by the WRDS signal activation pipeline."""

    n_price_rows: int
    n_fundamental_rows: int
    n_signal_rows: int
    n_signal_dates: int
    n_securities: int
    n_value_non_missing: int
    n_quality_non_missing: int
    value_coverage: float
    quality_coverage: float
    rows_written: int
    output_dir: Path
    diagnostics: SignalDiagnosticsResult | None
    coverage: pd.DataFrame


def load_wrds_signal_config(path: str | Path = "configs/wrds_signals.yaml") -> dict[str, Any]:
    """Load the WRDS signal activation config."""

    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"WRDS signal config not found: {p}")
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def _security_prefix(config: dict[str, Any]) -> str:
    return str(config.get("security_id_prefix", "CRSP:"))


def read_wrds_prices_daily(db_path: str | Path, config: dict[str, Any]) -> pd.DataFrame:
    """Read CRSP/WRDS daily prices from canonical `prices_daily`."""

    prefix = _security_prefix(config)
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT
                security_id,
                trade_date,
                close_price,
                adj_close,
                shares_out,
                ret_adj,
                dollar_volume,
                source_timestamp
            FROM prices_daily
            WHERE security_id LIKE ?
            ORDER BY security_id, trade_date
            """,
            [f"{prefix}%"],
        ).fetchdf()
    finally:
        con.close()
    if df.empty:
        raise RuntimeError("No WRDS/CRSP price rows found. Run the WRDS institutional pipeline first.")
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    return df


def read_wrds_security_master(db_path: str | Path, config: dict[str, Any]) -> pd.DataFrame:
    """Read CRSP/WRDS security metadata."""

    prefix = _security_prefix(config)
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT
                security_id,
                ticker,
                COALESCE(gics_sector, sector, 'Unknown') AS sector
            FROM security_master
            WHERE security_id LIKE ?
            ORDER BY security_id
            """,
            [f"{prefix}%"],
        ).fetchdf()
    finally:
        con.close()
    if not df.empty:
        df["sector"] = df["sector"].fillna("Unknown")
    return df


def read_wrds_fundamentals_pti(db_path: str | Path, config: dict[str, Any]) -> pd.DataFrame:
    """Read filing-date-safe WRDS fundamentals from canonical `fundamentals_pti`."""

    prefix = _security_prefix(config)
    con = connect(db_path)
    try:
        df = con.execute(
            """
            SELECT
                security_id,
                filing_date,
                fiscal_period_end,
                source_form,
                book_equity,
                total_assets,
                total_liab,
                revenue,
                gross_profit,
                operating_income,
                net_income,
                capex,
                cfo,
                accruals,
                leverage
            FROM fundamentals_pti
            WHERE security_id LIKE ?
            ORDER BY security_id, filing_date, fiscal_period_end
            """,
            [f"{prefix}%"],
        ).fetchdf()
    finally:
        con.close()
    if df.empty:
        raise RuntimeError("No WRDS/CRSP fundamentals_pti rows found. Run WRDS staged load before activation.")
    df["filing_date"] = pd.to_datetime(df["filing_date"])
    df["fiscal_period_end"] = pd.to_datetime(df["fiscal_period_end"])
    return df


def wrds_pit_audit_passed(db_path: str | Path) -> bool:
    """Return True if the WRDS fundamentals PIT audit has no failed rows."""

    con = connect(db_path)
    try:
        result = con.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN passed THEN 0 ELSE 1 END), 0) AS n_failed,
                COUNT(*) AS n_rows
            FROM pit_audit_log
            WHERE run_id = 'v1.1_wrds'
               OR source_table = 'fundamentals_pti'
               OR feature_name = 'fundamentals_pti'
            """
        ).fetchone()
    finally:
        con.close()
    if result is None:
        return False
    n_failed, n_rows = int(result[0]), int(result[1])
    return n_rows > 0 and n_failed == 0


def monthly_market_caps(prices: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Create month-end market caps for WRDS securities."""

    scale = float(config.get("fundamentals", {}).get("market_cap_shares_out_scale", 1.0))
    cols = ["security_id", "trade_date", "close_price", "adj_close", "shares_out"]
    monthly = select_month_end_rows(prices[cols], "trade_date")
    monthly = monthly.rename(columns={"trade_date": "signal_date"}).copy()
    monthly["signal_date"] = pd.to_datetime(monthly["signal_date"])
    price = pd.to_numeric(monthly["close_price"], errors="coerce").where(lambda s: s > 0)
    shares = pd.to_numeric(monthly["shares_out"], errors="coerce").where(lambda s: s > 0)
    monthly["market_cap"] = price * shares * scale
    return monthly[["security_id", "signal_date", "market_cap"]]


def build_wrds_price_signal_frame(db_path: str | Path, config: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build CRSP-only monthly price/volume signal frame."""

    prices = read_wrds_prices_daily(db_path, config)
    security_master = read_wrds_security_master(db_path, config)
    raw = compute_raw_price_signals(prices, config)
    monthly_raw = monthly_signal_candidates(raw, security_master)
    signals = preprocess_monthly_signals(monthly_raw, config)
    return signals, prices


def asof_join_fundamentals_to_signals(
    signals: pd.DataFrame,
    fundamentals: pd.DataFrame,
    market_caps: pd.DataFrame,
) -> pd.DataFrame:
    """Join latest fundamentals with filing_date <= signal_date.

    Uses a per-security merge_asof to avoid pandas sortedness edge cases and to
    make the information-set rule explicit.
    """

    if signals.empty:
        return signals.copy()
    base = signals.merge(market_caps, on=["security_id", "signal_date"], how="left")
    base["signal_date"] = pd.to_datetime(base["signal_date"])
    fundamentals = fundamentals.copy()
    fundamentals["filing_date"] = pd.to_datetime(fundamentals["filing_date"])

    pieces: list[pd.DataFrame] = []
    for security_id, left in base.groupby("security_id", sort=True):
        right = fundamentals.loc[fundamentals["security_id"] == security_id].copy()
        left = left.sort_values("signal_date").copy()
        if right.empty:
            for col in [
                "filing_date",
                "fiscal_period_end",
                "source_form",
                "book_equity",
                "total_assets",
                "total_liab",
                "revenue",
                "gross_profit",
                "operating_income",
                "net_income",
                "capex",
                "cfo",
                "accruals",
                "leverage",
            ]:
                left[col] = pd.NA
            pieces.append(left)
            continue
        right = right.drop(columns=["security_id"]).sort_values("filing_date")
        merged = pd.merge_asof(
            left,
            right,
            left_on="signal_date",
            right_on="filing_date",
            direction="backward",
            allow_exact_matches=True,
        )
        pieces.append(merged)

    out = pd.concat(pieces, ignore_index=True)
    assert_fundamental_pit_alignment(out.dropna(subset=["filing_date"]))
    return out.sort_values(["signal_date", "security_id"]).reset_index(drop=True)


def _component_weights_from_config(config: dict[str, Any]) -> dict[str, float]:
    mapping = {
        "momentum_12_1": "momentum_z",
        "lowvol": "lowvol_z",
        "liquidity": "liquidity_z",
        "value": "value_z",
        "quality": "quality_z",
    }
    weights: dict[str, float] = {}
    for key, col in mapping.items():
        cfg = config.get("components", {}).get(key, {})
        if cfg.get("enabled", False):
            weights[col] = float(cfg.get("weight", cfg.get("weight_when_enabled", 0.0)))
    if not weights:
        raise RuntimeError("WRDS signal activation config has no enabled signal weights.")
    return weights


def compute_wrds_value_quality_signals(
    *,
    db_path: str | Path,
    config: dict[str, Any],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build CRSP-only signal frame with activated value and quality."""

    if config.get("fundamentals", {}).get("require_pit_audit_passed", True):
        if not wrds_pit_audit_passed(db_path):
            raise RuntimeError("WRDS PIT audit has not passed. Refusing to activate value/quality signals.")

    signals, prices = build_wrds_price_signal_frame(db_path, config)
    fundamentals = read_wrds_fundamentals_pti(db_path, config)
    market_caps = monthly_market_caps(prices, config)
    joined = asof_join_fundamentals_to_signals(signals, fundamentals, market_caps)
    activated = add_value_quality_signals(
        joined,
        winsor_limits=tuple(config.get("preprocessing", {}).get("winsorize_quantiles", [0.01, 0.99])),
    )

    min_components = int(config.get("preprocessing", {}).get("minimum_non_missing_components", 3))
    weights = _component_weights_from_config(config)
    activated["composite_score"] = weighted_composite(activated, weights, min_non_missing=min_components)

    for col in CANONICAL_SIGNAL_COLUMNS:
        if col not in activated.columns:
            activated[col] = pd.NA
    return activated.sort_values(["signal_date", "security_id"]).reset_index(drop=True), prices


def _non_missing_count(frame: pd.DataFrame, column: str) -> int:
    """Return non-missing count for an optional column.

    Some unit tests and intermediate activation steps call coverage helpers before
    the final composite score has been constructed. Treat an absent optional
    column as zero coverage rather than raising a KeyError. This keeps the
    helper useful both for fully assembled signal panels and for diagnostics on
    partial value/quality frames.
    """

    if column not in frame.columns:
        return 0
    return int(frame[column].notna().sum())


def _non_missing_pct(frame: pd.DataFrame, column: str) -> float:
    """Return non-missing fraction for an optional column."""

    if len(frame) == 0 or column not in frame.columns:
        return 0.0
    return float(frame[column].notna().mean())


def value_quality_coverage(signals: pd.DataFrame) -> pd.DataFrame:
    """Date-level coverage for value, quality, and optional composite scores.

    `value_quality_coverage` is intentionally tolerant of partial signal frames.
    `add_value_quality_signals()` creates value/quality columns, while
    `compute_wrds_value_quality_signals()` later creates `composite_score`. When
    called between those steps, coverage should report `n_composite = 0` instead
    of failing.
    """

    if signals.empty:
        return pd.DataFrame(
            columns=[
                "signal_date",
                "n_names",
                "n_value",
                "n_quality",
                "pct_value",
                "pct_quality",
                "n_composite",
            ]
        )
    if "signal_date" not in signals.columns:
        raise KeyError("value_quality_coverage requires a signal_date column")

    rows: list[dict[str, object]] = []
    for dt, g in signals.groupby("signal_date", sort=True):
        n = int(len(g))
        rows.append(
            {
                "signal_date": dt,
                "n_names": n,
                "n_value": _non_missing_count(g, "value_z"),
                "n_quality": _non_missing_count(g, "quality_z"),
                "pct_value": _non_missing_pct(g, "value_z"),
                "pct_quality": _non_missing_pct(g, "quality_z"),
                "n_composite": _non_missing_count(g, "composite_score"),
            }
        )
    return pd.DataFrame(rows)


def run_wrds_value_quality_activation(
    *,
    db_path: str | Path = "data/processed/research.duckdb",
    config_path: str | Path = "configs/wrds_signals.yaml",
    output_dir: str | Path = "data/processed/signals_wrds",
    persist: bool = True,
    diagnostics: bool = True,
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
) -> WRDSSignalActivationResult:
    """Run WRDS value/quality activation end to end."""

    config = load_wrds_signal_config(config_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    signals, prices = compute_wrds_value_quality_signals(db_path=db_path, config=config)
    rows_written = upsert_factor_signals_monthly(signals[CANONICAL_SIGNAL_COLUMNS], db_path) if persist else 0
    coverage = value_quality_coverage(signals)
    signals[CANONICAL_SIGNAL_COLUMNS].to_csv(out_dir / "wrds_factor_signals_monthly.csv", index=False)
    coverage.to_csv(out_dir / "wrds_value_quality_coverage.csv", index=False)

    diag_result: SignalDiagnosticsResult | None = None
    if diagnostics:
        diag_result = run_signal_diagnostics(
            signals[CANONICAL_SIGNAL_COLUMNS],
            prices,
            output_dir=out_dir,
            signal_cols=["momentum_z", "lowvol_z", "liquidity_z", "value_z", "quality_z", "composite_score"],
            horizons_months=horizons_months,
        )

    n = len(signals)
    n_value = int(signals["value_z"].notna().sum())
    n_quality = int(signals["quality_z"].notna().sum())
    return WRDSSignalActivationResult(
        n_price_rows=int(len(prices)),
        n_fundamental_rows=int(read_wrds_fundamentals_pti(db_path, config).shape[0]),
        n_signal_rows=int(n),
        n_signal_dates=int(signals["signal_date"].nunique()),
        n_securities=int(signals["security_id"].nunique()),
        n_value_non_missing=n_value,
        n_quality_non_missing=n_quality,
        value_coverage=float(n_value / n) if n else 0.0,
        quality_coverage=float(n_quality / n) if n else 0.0,
        rows_written=rows_written,
        output_dir=out_dir,
        diagnostics=diag_result,
        coverage=coverage,
    )
