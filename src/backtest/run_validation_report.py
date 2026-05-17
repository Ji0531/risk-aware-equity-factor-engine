"""CLI for Week 9 validation and robustness report."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.backtest.validation import run_validation_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Week 9 validation and robustness report")
    parser.add_argument("--db", default="data/processed/research.duckdb", help="DuckDB database path")
    parser.add_argument("--validation-config", default="configs/validation.yaml", help="Validation YAML config")
    parser.add_argument("--cost-dir", default="data/processed/costs_capacity", help="Week 5 artifact directory")
    parser.add_argument("--optimized-dir", default="data/processed/optimized", help="Week 6 artifact directory")
    parser.add_argument("--risk-dir", default="data/processed/risk", help="Week 7 artifact directory")
    parser.add_argument("--regime-dir", default="data/processed/regime", help="Week 8 artifact directory")
    parser.add_argument("--signal-dir", default="data/processed/signals", help="Week 3 signal artifact directory")
    parser.add_argument("--output-dir", default="data/processed/validation", help="Output directory")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_validation_report(
        db_path=args.db,
        validation_config_path=args.validation_config,
        cost_dir=args.cost_dir,
        optimized_dir=args.optimized_dir,
        risk_dir=args.risk_dir,
        regime_dir=args.regime_dir,
        signal_dir=args.signal_dir,
        output_dir=args.output_dir,
    )
    print("Week 9 validation and robustness summary")
    print(f"  return_rows: {result.return_rows}")
    print(f"  subperiod_rows: {result.subperiod_rows}")
    print(f"  purged_cv_rows: {result.purged_cv_rows}")
    print(f"  bootstrap_rows: {result.bootstrap_rows}")
    print(f"  pbo_rows: {result.pbo_rows}")
    print(f"  acceptance_rows: {result.acceptance_rows}")
    print(f"  passed_dimensions: {result.passed_dimensions}")
    print(f"  overall_passed: {result.overall_passed}")
    print(f"  output_dir: {result.output_dir}")

    out = Path(result.output_dir)
    acc_path = out / "validation_acceptance_summary.csv"
    sub_path = out / "validation_subperiod_performance.csv"
    pbo_path = out / "validation_pbo_proxy.csv"
    if acc_path.exists():
        acc = pd.read_csv(acc_path)
        print("\nValidation acceptance summary")
        print(acc.to_string(index=False))
    if pbo_path.exists():
        pbo = pd.read_csv(pbo_path)
        print("\nPBO proxy summary")
        print(pbo.to_string(index=False))
    if sub_path.exists():
        sub = pd.read_csv(sub_path)
        cols = [c for c in ["subperiod", "strategy", "cost_tier", "variant", "annualized_return", "sharpe", "max_drawdown", "positive_sharpe"] if c in sub.columns]
        print("\nSubperiod performance: first rows")
        print(sub[cols].head(30).to_string(index=False))


if __name__ == "__main__":
    main()
