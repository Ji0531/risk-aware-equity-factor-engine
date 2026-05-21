#!/usr/bin/env python3
"""Create a local experiment DuckDB by mutating WRDS factor signals.

This script is for local research only. The copied DB can contain WRDS-derived
security-level data, so do not publish it. It is useful when you want quick
experiments without re-querying WRDS.

Examples:
    # Remove quality from composite and reweight other factors.
    python scripts/make_wrds_experiment_db.py \
      --base-db data/processed/research.duckdb \
      --out-db data/processed/experiments/no_quality/research.duckdb \
      --mode no_quality

    # Flip quality_z sign and recompute composite.
    python scripts/make_wrds_experiment_db.py \
      --base-db data/processed/research.duckdb \
      --out-db data/processed/experiments/quality_flip/research.duckdb \
      --mode quality_flip
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import duckdb


DEFAULT_WEIGHTS = {
    "momentum_z": 0.25,
    "lowvol_z": 0.20,
    "liquidity_z": 0.10,
    "value_z": 0.25,
    "quality_z": 0.20,
}

MODE_WEIGHTS = {
    "base_recompute": DEFAULT_WEIGHTS,
    "no_quality": {
        "momentum_z": 0.25,
        "lowvol_z": 0.35,
        "liquidity_z": 0.10,
        "value_z": 0.30,
        "quality_z": 0.00,
    },
    "lowvol_value": {
        "momentum_z": 0.10,
        "lowvol_z": 0.45,
        "liquidity_z": 0.10,
        "value_z": 0.35,
        "quality_z": 0.00,
    },
    "quality_flip": DEFAULT_WEIGHTS,
}


def parse_weight_overrides(items: list[str] | None, base: dict[str, float]) -> dict[str, float]:
    weights = dict(base)
    if not items:
        return weights
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid weight override `{item}`. Use column=value, e.g. lowvol_z=0.45")
        key, value = item.split("=", 1)
        key = key.strip()
        if key not in weights:
            raise ValueError(f"Unknown weight column `{key}`. Allowed: {sorted(weights)}")
        weights[key] = float(value)
    return weights


def recompute_composite(con: duckdb.DuckDBPyConnection, weights: dict[str, float]) -> None:
    numerator_terms = []
    denominator_terms = []
    for col, weight in weights.items():
        if weight == 0:
            continue
        numerator_terms.append(f"CASE WHEN {col} IS NOT NULL THEN {weight} * {col} ELSE 0 END")
        denominator_terms.append(f"CASE WHEN {col} IS NOT NULL THEN {weight} ELSE 0 END")
    if not numerator_terms:
        raise ValueError("At least one non-zero component weight is required.")
    numerator = " + ".join(numerator_terms)
    denominator = " + ".join(denominator_terms)
    con.execute(
        f"""
        UPDATE factor_signals_monthly
        SET composite_score = ({numerator}) / NULLIF(({denominator}), 0)
        """
    )


def summarize(con: duckdb.DuckDBPyConnection) -> dict[str, object]:
    out: dict[str, object] = {}
    out["signal_rows"] = con.execute("SELECT COUNT(*) FROM factor_signals_monthly").fetchone()[0]
    for col in ["momentum_z", "lowvol_z", "liquidity_z", "value_z", "quality_z", "composite_score"]:
        out[f"{col}_non_missing"] = con.execute(
            f"SELECT COUNT(*) FROM factor_signals_monthly WHERE {col} IS NOT NULL"
        ).fetchone()[0]
    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a local WRDS experiment DB.")
    parser.add_argument("--base-db", default="data/processed/research.duckdb")
    parser.add_argument("--out-db", required=True)
    parser.add_argument(
        "--mode",
        choices=sorted(MODE_WEIGHTS),
        default="no_quality",
        help="Predefined mutation/reweighting mode.",
    )
    parser.add_argument(
        "--weight",
        action="append",
        help="Optional component override like lowvol_z=0.45. Can be repeated.",
    )
    parser.add_argument("--overwrite", action="store_true", help="Overwrite out-db if it exists.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    base_db = Path(args.base_db)
    out_db = Path(args.out_db)
    if not base_db.exists():
        raise SystemExit(f"Base DB not found: {base_db}")
    if out_db.exists() and not args.overwrite:
        raise SystemExit(f"Output DB already exists: {out_db}. Use --overwrite to replace it.")

    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()
    shutil.copy2(base_db, out_db)

    weights = parse_weight_overrides(args.weight, MODE_WEIGHTS[args.mode])
    con = duckdb.connect(str(out_db))
    try:
        if args.mode == "quality_flip":
            con.execute("UPDATE factor_signals_monthly SET quality_z = -quality_z WHERE quality_z IS NOT NULL")
        recompute_composite(con, weights)
        summary = summarize(con)
    finally:
        con.close()

    print("WRDS experiment DB created")
    print(f"  mode: {args.mode}")
    print(f"  base_db: {base_db}")
    print(f"  out_db: {out_db}")
    print(f"  weights: {weights}")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    print("Do not publish this DB; it may contain WRDS-derived security-level data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
