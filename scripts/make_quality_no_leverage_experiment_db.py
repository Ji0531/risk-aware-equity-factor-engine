from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
import numpy as np
import pandas as pd

from src.signals.preprocess import cross_sectional_zscore, winsorize_series
from src.signals.wrds_value_quality_pipeline import (
    asof_join_fundamentals_to_signals,
    build_wrds_price_signal_frame,
    load_wrds_signal_config,
    monthly_market_caps,
    read_wrds_fundamentals_pti,
)


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    den = pd.to_numeric(den, errors="coerce").replace(0, np.nan)
    out = pd.to_numeric(num, errors="coerce") / den
    return out.replace([np.inf, -np.inf], np.nan)


def _z_by_date(
    frame: pd.DataFrame,
    raw_col: str,
    out_col: str,
    lower: float,
    upper: float,
) -> pd.DataFrame:
    pieces: list[pd.DataFrame] = []

    for _, g in frame.groupby("signal_date", sort=True):
        local = g.copy()
        clipped = winsorize_series(local[raw_col], lower=lower, upper=upper)
        local[out_col] = cross_sectional_zscore(clipped)
        pieces.append(local)

    if not pieces:
        out = frame.copy()
        out[out_col] = pd.NA
        return out

    return pd.concat(pieces, ignore_index=True)


def _composite_sql(weights: dict[str, float]) -> str:
    weighted_terms = []
    denominator_terms = []

    for col, weight in weights.items():
        weighted_terms.append(f"COALESCE({col} * {weight}, 0.0)")
        denominator_terms.append(f"CASE WHEN {col} IS NOT NULL THEN {weight} ELSE 0.0 END")

    numerator = " + ".join(weighted_terms)
    denominator = " + ".join(denominator_terms)

    return f"""
    CASE
      WHEN ({denominator}) = 0 THEN NULL
      ELSE ({numerator}) / NULLIF(({denominator}), 0)
    END
    """


def build_quality_no_leverage_frame(db_path: Path, config_path: Path) -> pd.DataFrame:
    cfg = load_wrds_signal_config(config_path)
    lower, upper = cfg.get("preprocessing", {}).get("winsorize_quantiles", [0.01, 0.99])

    print("Building quality_no_leverage_z...")
    print(f"  db_path: {db_path}")
    print(f"  config_path: {config_path}")

    signals, prices = build_wrds_price_signal_frame(db_path, cfg)
    fundamentals = read_wrds_fundamentals_pti(db_path, cfg)
    market_caps = monthly_market_caps(prices, cfg)

    joined = asof_join_fundamentals_to_signals(signals, fundamentals, market_caps)

    required = {
        "security_id",
        "signal_date",
        "gross_profit",
        "total_assets",
        "accruals",
    }
    missing = sorted(required.difference(joined.columns))
    if missing:
        raise SystemExit(f"Missing required columns after join: {missing}")

    joined["gp_raw"] = _safe_div(joined["gross_profit"], joined["total_assets"])
    joined["accruals_scaled_raw"] = _safe_div(joined["accruals"], joined["total_assets"])

    joined["quality_no_leverage_raw"] = (
        joined["gp_raw"] - joined["accruals_scaled_raw"]
    ).replace([np.inf, -np.inf], np.nan)

    q = joined[
        ["security_id", "signal_date", "quality_no_leverage_raw"]
    ].copy()

    q = _z_by_date(
        q,
        raw_col="quality_no_leverage_raw",
        out_col="quality_no_leverage_z",
        lower=lower,
        upper=upper,
    )

    q = q[["security_id", "signal_date", "quality_no_leverage_z"]].copy()
    q["signal_date"] = pd.to_datetime(q["signal_date"]).dt.date

    return q


def update_experiment_db(
    out_db: Path,
    q: pd.DataFrame,
    weights: dict[str, float],
) -> dict[str, int | float]:
    con = duckdb.connect(str(out_db))

    try:
        tables = {
            row[0]
            for row in con.execute("SHOW TABLES").fetchall()
        }
        if "factor_signals_monthly" not in tables:
            raise SystemExit("factor_signals_monthly table not found.")

        columns = {
            row[1]
            for row in con.execute("PRAGMA table_info('factor_signals_monthly')").fetchall()
        }

        if "quality_no_leverage_z" not in columns:
            con.execute("ALTER TABLE factor_signals_monthly ADD COLUMN quality_no_leverage_z DOUBLE")

        con.register("qnl_frame", q)
        con.execute("""
            CREATE OR REPLACE TEMP TABLE qnl_tmp AS
            SELECT
                security_id,
                CAST(signal_date AS DATE) AS signal_date,
                CAST(quality_no_leverage_z AS DOUBLE) AS quality_no_leverage_z
            FROM qnl_frame
        """)

        con.execute("""
            UPDATE factor_signals_monthly AS f
            SET
                quality_no_leverage_z = q.quality_no_leverage_z,
                quality_z = q.quality_no_leverage_z
            FROM qnl_tmp AS q
            WHERE f.security_id = q.security_id
              AND CAST(f.signal_date AS DATE) = q.signal_date
        """)

        comp_expr = _composite_sql(weights)
        con.execute(f"""
            UPDATE factor_signals_monthly
            SET composite_score = {comp_expr}
        """)

        summary = con.execute("""
            SELECT
                COUNT(*) AS signal_rows,
                COUNT(quality_no_leverage_z) AS quality_no_leverage_non_missing,
                COUNT(quality_z) AS quality_z_non_missing,
                COUNT(composite_score) AS composite_score_non_missing
            FROM factor_signals_monthly
        """).fetchdf().iloc[0].to_dict()

        return {
            "signal_rows": int(summary["signal_rows"]),
            "quality_no_leverage_non_missing": int(summary["quality_no_leverage_non_missing"]),
            "quality_z_non_missing": int(summary["quality_z_non_missing"]),
            "composite_score_non_missing": int(summary["composite_score_non_missing"]),
        }
    finally:
        con.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a quality-no-leverage WRDS experiment DB.")
    parser.add_argument("--base-db", default="data/processed/research.duckdb")
    parser.add_argument("--out-db", default="data/processed/experiments/quality_no_leverage/research.duckdb")
    parser.add_argument("--signal-config", default="configs/wrds_signals.yaml")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    base_db = Path(args.base_db)
    out_db = Path(args.out_db)
    config_path = Path(args.signal_config)

    if not base_db.exists():
        raise SystemExit(f"Missing base DB: {base_db}")
    if not config_path.exists():
        raise SystemExit(f"Missing signal config: {config_path}")

    if out_db.exists():
        if not args.overwrite:
            raise SystemExit(f"Output DB exists. Use --overwrite to replace: {out_db}")
        out_db.unlink()

    out_db.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(base_db, out_db)

    q = build_quality_no_leverage_frame(out_db, config_path)

    weights = {
        "momentum_z": 0.25,
        "lowvol_z": 0.20,
        "liquidity_z": 0.10,
        "value_z": 0.25,
        "quality_z": 0.20,
    }

    summary = update_experiment_db(out_db, q, weights)

    print("WRDS quality-no-leverage experiment DB created")
    print(f"  base_db: {base_db}")
    print(f"  out_db: {out_db}")
    print(f"  weights: {weights}")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    print("Do not publish this DB; it may contain WRDS-derived security-level data.")


if __name__ == "__main__":
    main()
