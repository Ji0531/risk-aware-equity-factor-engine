"""CLI for Week 6 constrained optimizer backtests."""

from __future__ import annotations

import argparse

import yaml

from src.backtest.optimized_engine import run_optimized_backtests


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Week 6 constrained MVO backtests")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--optimizer-config", default="configs/optimizer.yaml")
    parser.add_argument("--output-dir", default="data/processed/optimized")
    parser.add_argument("--no-persist", action="store_true")
    args = parser.parse_args()

    with open(args.optimizer_config, "r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh) or {}

    result = run_optimized_backtests(
        db_path=args.db,
        optimizer_config_raw=config,
        output_dir=args.output_dir,
        persist=not args.no_persist,
    )

    print("Week 6 constrained optimizer summary")
    print(f"  optimized_strategies: {result.metrics['strategy'].nunique() if not result.metrics.empty else 0}")
    print(f"  daily_return_rows: {len(result.daily_returns)}")
    print(f"  weight_rows: {len(result.weights)}")
    print(f"  trade_rows: {len(result.trades)}")
    print(f"  risk_snapshot_rows: {len(result.risk_snapshots)}")
    print(f"  optimizer_diagnostic_rows: {len(result.optimizer_diagnostics)}")
    print(f"  output_dir: {args.output_dir}")
    print("\nOptimizer acceptance summary")
    print(result.acceptance_summary.to_string(index=False))
    print("\nMetrics: first rows")
    cols = ["strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "avg_one_way_turnover"]
    present = [c for c in cols if c in result.metrics.columns]
    print(result.metrics[present].to_string(index=False))


if __name__ == "__main__":
    main()
