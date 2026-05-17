"""CLI for Week 8 conservative regime overlay."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.regime.regime_pipeline import run_regime_overlay_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Week 8 rule-based regime overlay")
    parser.add_argument("--db", default="data/processed/research.duckdb", help="DuckDB path")
    parser.add_argument("--regime-config", default="configs/regime.yaml", help="Regime YAML config path")
    parser.add_argument("--cost-dir", default="data/processed/costs_capacity", help="Week 5 artifact directory")
    parser.add_argument("--optimized-dir", default="data/processed/optimized", help="Week 6 artifact directory")
    parser.add_argument("--output-dir", default="data/processed/regime", help="Output directory")
    parser.add_argument("--no-persist", action="store_true", help="Do not persist week8 risk snapshots")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_regime_overlay_pipeline(
        db_path=args.db,
        regime_config_path=args.regime_config,
        cost_dir=args.cost_dir,
        optimized_dir=args.optimized_dir,
        output_dir=args.output_dir,
        persist=not args.no_persist,
    )
    print("Week 8 conservative regime overlay summary")
    print(f"  regime_rows: {result.regime_rows}")
    print(f"  overlay_return_rows: {result.overlay_return_rows}")
    print(f"  metric_rows: {result.metric_rows}")
    print(f"  ablation_rows: {result.ablation_rows}")
    print(f"  acceptance_rows: {result.acceptance_rows}")
    print(f"  passed_count: {result.passed_count}/{result.acceptance_rows}")
    print(f"  risk_snapshot_rows: {result.risk_snapshot_rows}")
    print(f"  output_dir: {result.output_dir}")

    accept_path = Path(result.output_dir) / "regime_acceptance_summary.csv"
    ablation_path = Path(result.output_dir) / "regime_overlay_ablation.csv"
    state_path = Path(result.output_dir) / "regime_state_summary.csv"
    if state_path.exists():
        states = pd.read_csv(state_path)
        print("\nRegime state summary")
        print(states.to_string(index=False))
    if accept_path.exists():
        accept = pd.read_csv(accept_path)
        print("\nRegime acceptance summary: first rows")
        print(accept.head(30).to_string(index=False))
    if ablation_path.exists():
        ablation = pd.read_csv(ablation_path)
        cols = [
            c
            for c in [
                "strategy",
                "cost_tier",
                "annualized_return_delta",
                "sharpe_delta",
                "max_drawdown_delta",
                "es_95_delta",
                "avg_abs_exposure_scale_change_overlay",
                "passed",
            ]
            if c in ablation.columns
        ]
        print("\nRegime ablation summary: first rows")
        print(ablation[cols].head(30).to_string(index=False))


if __name__ == "__main__":
    main()
