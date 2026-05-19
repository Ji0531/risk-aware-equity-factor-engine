"""CLI entrypoint for v1.2.0 WRDS portfolio/risk report generation."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.wrds_portfolio_report import run_wrds_portfolio_report_update


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate v1.2.0 WRDS portfolio/risk release artifacts.")
    parser.add_argument(
        "--config",
        default="configs/wrds_portfolio_release.yaml",
        help="Path to v1.2.0 WRDS portfolio release config.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_wrds_portfolio_report_update(Path(args.config))

    print("v1.2.0 WRDS portfolio/risk report update summary")
    for key, value in result.items():
        if key.endswith("_path"):
            print(f"  {key}: {value}")
    print(f"  acceptance_rows: {result.get('acceptance_rows', 0)}")
    print(f"  acceptance_passed: {result.get('acceptance_passed', 0)}/{result.get('acceptance_rows', 0)}")
    print("  licensed WRDS rows were not printed; only aggregate diagnostics were used.")


if __name__ == "__main__":
    main()
