"""CLI for Week 5 transaction cost and capacity reporting."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.execution.cost_capacity_pipeline import run_cost_capacity_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Week 5 costs and capacity analytics")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--execution-config", default="configs/execution.yaml")
    parser.add_argument("--backtest-dir", default="data/processed/backtests")
    parser.add_argument("--output-dir", default="data/processed/costs_capacity")
    parser.add_argument("--run-id-prefix", default="week4")
    parser.add_argument("--no-persist", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_cost_capacity_pipeline(
        db_path=args.db,
        execution_config_path=args.execution_config,
        backtest_dir=args.backtest_dir,
        output_dir=args.output_dir,
        persist=not args.no_persist,
        run_id_prefix=args.run_id_prefix,
    )
    print("Week 5 costs and capacity summary")
    print(f"  costed_daily_rows: {result.costed_daily_rows}")
    print(f"  cost_metric_rows: {result.cost_metric_rows}")
    print(f"  trade_cost_rows: {result.trade_cost_rows}")
    print(f"  capacity_rows: {result.capacity_rows}")
    print(f"  capacity_summary_rows: {result.capacity_summary_rows}")
    print(f"  adv_breach_count: {result.adv_breach_count}")
    print(f"  output_dir: {result.output_dir}")

    metrics_path = Path(result.output_dir) / "baseline_metrics_cost_tiers.csv"
    if metrics_path.exists():
        metrics = pd.read_csv(metrics_path)
        cols = [
            "strategy",
            "cost_tier",
            "annualized_return",
            "annualized_volatility",
            "sharpe",
            "max_drawdown",
            "avg_one_way_turnover",
        ]
        print("\nCost-tier metrics: first rows")
        print(metrics[cols].head(25).to_string(index=False))

    capacity_path = Path(result.output_dir) / "capacity_summary.csv"
    if capacity_path.exists():
        capacity = pd.read_csv(capacity_path)
        print("\nCapacity summary")
        print(capacity.to_string(index=False))


if __name__ == "__main__":
    main()
