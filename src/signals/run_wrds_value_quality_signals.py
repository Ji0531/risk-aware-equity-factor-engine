"""CLI for v1.1 WRDS value/quality signal activation."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.data.config import load_project_env
from src.data.database import initialize_database
from src.signals.wrds_value_quality_pipeline import run_wrds_value_quality_activation


def _parse_horizons(value: str) -> list[int]:
    horizons = [int(x.strip()) for x in value.split(",") if x.strip()]
    if not horizons or any(h <= 0 for h in horizons):
        raise argparse.ArgumentTypeError("horizons must be positive comma-separated integers")
    return horizons


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Activate WRDS PIT value/quality signals.")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--config", default="configs/wrds_signals.yaml")
    parser.add_argument("--output-dir", default="data/processed/signals_wrds")
    parser.add_argument("--horizons", type=_parse_horizons, default=[1, 3, 6, 12])
    parser.add_argument("--no-persist", action="store_true")
    parser.add_argument("--skip-diagnostics", action="store_true")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    result = run_wrds_value_quality_activation(
        db_path=args.db,
        config_path=args.config,
        output_dir=args.output_dir,
        persist=not args.no_persist,
        diagnostics=not args.skip_diagnostics,
        horizons_months=args.horizons,
    )

    print("v1.1 WRDS value/quality signal activation summary")
    print(f"  price_rows: {result.n_price_rows}")
    print(f"  fundamental_rows: {result.n_fundamental_rows}")
    print(f"  signal_rows_built: {result.n_signal_rows}")
    print(f"  rows_written: {result.rows_written}")
    print(f"  signal_dates: {result.n_signal_dates}")
    print(f"  securities: {result.n_securities}")
    print(f"  value_non_missing: {result.n_value_non_missing}")
    print(f"  quality_non_missing: {result.n_quality_non_missing}")
    print(f"  value_coverage: {result.value_coverage:.4f}")
    print(f"  quality_coverage: {result.quality_coverage:.4f}")
    print(f"  output_dir: {Path(result.output_dir)}")
    print("  licensed WRDS rows were not printed; only counts and derived diagnostics are shown.")

    if result.diagnostics is not None:
        print("\nIC summary: first rows")
        if result.diagnostics.ic_summary.empty:
            print("  IC summary is empty. Check forward-return coverage and sample size.")
        else:
            print(result.diagnostics.ic_summary.head(20).to_string(index=False))
        print("\nDiagnostics written:")
        for name in [
            "wrds_factor_signals_monthly.csv",
            "wrds_value_quality_coverage.csv",
            "signal_diagnostic_panel.csv",
            "signal_missingness.csv",
            "signal_ic_by_date.csv",
            "signal_ic_summary.csv",
            "quintile_spreads.csv",
            "signal_correlations.csv",
            "signal_turnover.csv",
        ]:
            print(f"  - {Path(args.output_dir) / name}")


if __name__ == "__main__":
    main()
