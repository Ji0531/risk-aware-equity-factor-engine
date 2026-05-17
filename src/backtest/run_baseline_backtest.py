"""CLI for Week 4 baseline portfolios."""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

from src.backtest.engine import BaselineBacktestConfig, run_baseline_backtests
from src.portfolio.baseline import strategy_specs_from_config


def _load_yaml(path: str | Path) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Week 4 baseline portfolio backtests")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--backtest-config", default="configs/backtest.yaml")
    parser.add_argument("--optimizer-config", default="configs/optimizer.yaml")
    parser.add_argument("--output-dir", default="data/processed/backtests")
    parser.add_argument("--run-id-prefix", default=None)
    parser.add_argument("--linear-cost-bps", type=float, default=None)
    parser.add_argument("--no-persist", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    backtest_cfg = _load_yaml(args.backtest_config)
    optimizer_cfg = _load_yaml(args.optimizer_config)

    default_max_weight = float(
        optimizer_cfg.get("constraints", {}).get(
            "max_weight", optimizer_cfg.get("rank_weight", {}).get("max_weight", 0.03)
        )
    )
    strategy_items = backtest_cfg.get("portfolio", {}).get("baseline_strategies", ["equal_weight"])
    specs = strategy_specs_from_config(strategy_items, default_max_weight=default_max_weight)

    execution_cfg = backtest_cfg.get("execution", {})
    config = BaselineBacktestConfig(
        starting_value=float(backtest_cfg.get("portfolio", {}).get("starting_cash", 10_000_000.0)),
        linear_cost_bps=float(
            args.linear_cost_bps
            if args.linear_cost_bps is not None
            else execution_cfg.get("linear_cost_bps", 5.0)
        ),
        run_id_prefix=str(args.run_id_prefix or backtest_cfg.get("run_id_prefix", "week4")),
    )

    result = run_baseline_backtests(
        db_path=args.db,
        strategy_specs=specs,
        config=config,
        output_dir=args.output_dir,
        persist=not args.no_persist,
    )

    print("Week 4 baseline portfolio summary")
    print(f"  strategies_run: {result.metrics['strategy'].nunique()}")
    print(f"  daily_return_rows: {len(result.daily_returns)}")
    print(f"  weight_rows: {len(result.weights)}")
    print(f"  trade_rows: {len(result.trades)}")
    print(f"  risk_snapshot_rows: {len(result.risk_snapshots)}")
    print(f"  output_dir: {args.output_dir}")
    print("\nMetrics: first rows")
    cols = [
        "strategy",
        "cost_tier",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "avg_one_way_turnover",
    ]
    print(result.metrics[cols].to_string(index=False))


if __name__ == "__main__":
    main()
