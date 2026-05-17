"""CLI for Week 7 risk, attribution, and stress report."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.risk.risk_pipeline import run_risk_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Week 7 risk and attribution report")
    parser.add_argument("--db", default="data/processed/research.duckdb", help="DuckDB database path")
    parser.add_argument("--risk-config", default="configs/risk.yaml", help="Risk config YAML path")
    parser.add_argument("--backtest-dir", default="data/processed/backtests", help="Week 4 backtest artifact directory")
    parser.add_argument("--cost-dir", default="data/processed/costs_capacity", help="Week 5 cost/capacity artifact directory")
    parser.add_argument("--optimized-dir", default="data/processed/optimized", help="Week 6 optimized artifact directory")
    parser.add_argument("--output-dir", default="data/processed/risk", help="Output directory")
    parser.add_argument("--no-persist", action="store_true", help="Do not persist Week 7 snapshots to DuckDB")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    summary = run_risk_report(
        db_path=args.db,
        risk_config_path=args.risk_config,
        backtest_dir=args.backtest_dir,
        cost_dir=args.cost_dir,
        optimized_dir=args.optimized_dir,
        output_dir=args.output_dir,
        persist=not args.no_persist,
    )
    print("Week 7 risk and attribution summary")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    out = Path(args.output_dir)
    acc_path = out / "risk_acceptance_summary.csv"
    perf_path = out / "risk_performance_summary.csv"
    if acc_path.exists():
        acc = pd.read_csv(acc_path)
        print("\nRisk acceptance summary: first rows")
        print(acc.head(20).to_string(index=False))
    if perf_path.exists():
        perf = pd.read_csv(perf_path)
        cols = [c for c in ["strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "var_95", "es_95", "var_99", "es_99"] if c in perf.columns]
        print("\nRisk performance summary: first rows")
        print(perf[cols].head(20).to_string(index=False))


if __name__ == "__main__":
    main()
