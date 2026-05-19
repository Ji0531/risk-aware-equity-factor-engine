"""CLI for v1.1 public-vs-WRDS comparison."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.wrds_public_comparison import run_public_vs_wrds_comparison


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run public-vs-WRDS comparison without printing licensed rows.")
    parser.add_argument("--config", default="configs/wrds_comparison.yaml", help="Path to comparison YAML config.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_public_vs_wrds_comparison(Path(args.config))

    print("v1.1 public-vs-WRDS comparison summary")
    print(f"  output_dir: {result.output_dir}")
    print(f"  wrds_signal_dir_used: {result.wrds_signal_dir}")
    print(f"  panel_rows: {result.panel_rows}")
    print(f"  ic_comparison_rows: {result.ic_rows}")
    print(f"  acceptance_rows: {result.acceptance_rows}")
    print(f"  acceptance_passed: {result.acceptance_passed}/{result.acceptance_rows}")
    print("  licensed WRDS rows were not printed; only counts and derived diagnostics are shown.")


if __name__ == "__main__":
    main()
