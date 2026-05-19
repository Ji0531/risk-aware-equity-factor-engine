"""CLI for v1.2.0 WRDS portfolio/risk extension."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.backtest.wrds_portfolio_risk import run_wrds_portfolio_risk


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run v1.2.0 WRDS portfolio/risk extension.")
    parser.add_argument("--config", default="configs/wrds_portfolio_risk.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_wrds_portfolio_risk(Path(args.config))
    print("v1.2.0 WRDS portfolio/risk summary")
    for key, value in result.items():
        print(f"  {key}: {value}")
    print("  licensed WRDS rows were not printed; only aggregate diagnostics were shown.")


if __name__ == "__main__":
    main()
