"""Command-line entry point for Week 3 signal engine."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from src.data.config import load_project_env
from src.data.database import initialize_database
from src.signals.pipeline import run_week3_signal_pipeline


def _parse_horizons(value: str) -> list[int]:
    horizons = [int(x.strip()) for x in value.split(",") if x.strip()]
    if not horizons or any(h <= 0 for h in horizons):
        raise argparse.ArgumentTypeError("horizons must be positive comma-separated integers")
    return horizons


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Run Week 3 monthly signal engine and diagnostics.")
    parser.add_argument("--db", default=os.getenv("RISK_ENGINE_DB_PATH", "data/processed/research.duckdb"))
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--config", default="configs/signals.yaml")
    parser.add_argument("--output-dir", default="data/processed/signals")
    parser.add_argument("--horizons", type=_parse_horizons, default=[1, 3, 6, 12])
    parser.add_argument("--no-persist", action="store_true", help="Build diagnostics without writing factor_signals_monthly.")
    parser.add_argument("--skip-diagnostics", action="store_true")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    result = run_week3_signal_pipeline(
        db_path=args.db,
        config_path=args.config,
        output_dir=args.output_dir,
        persist=not args.no_persist,
        diagnostics=not args.skip_diagnostics,
        horizons_months=args.horizons,
    )

    print("Week 3 signal pipeline summary")
    print(f"  signal_rows_built: {result.n_signal_rows}")
    print(f"  rows_written: {result.rows_written}")
    print(f"  signal_dates: {result.n_signal_dates}")
    print(f"  securities: {result.n_securities}")
    print(f"  output_dir: {Path(result.output_dir)}")
    print("  deferred_components: value_z, quality_z require PIT fundamentals")

    if result.diagnostics is not None:
        print("\nIC summary: first rows")
        if result.diagnostics.ic_summary.empty:
            print("  IC summary is empty. Check forward-return coverage.")
        else:
            print(result.diagnostics.ic_summary.head(20).to_string(index=False))
        print("\nDiagnostics written:")
        for name in [
            "factor_signals_monthly.csv",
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
