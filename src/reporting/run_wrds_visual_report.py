"""CLI entrypoint for aggregate-only WRDS visual report generation."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.wrds_visual_report import run_visual_report, run_wrds_visual_report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate aggregate-only WRDS visual report PNGs and Markdown.")
    parser.add_argument("--config", default=None, help="Optional YAML config path. Overrides individual path flags when supplied.")
    parser.add_argument("--portfolio-dir", default="data/processed/wrds_portfolio_risk")
    parser.add_argument("--signal-dir", default="data/processed/signals_wrds_full")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--report-path", default=None)
    parser.add_argument("--cost-tier", default="gross")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.config:
        result = run_visual_report(Path(args.config))
    else:
        result = run_wrds_visual_report(
            portfolio_dir=Path(args.portfolio_dir),
            signal_dir=Path(args.signal_dir),
            output_dir=Path(args.output_dir) if args.output_dir else None,
            report_path=Path(args.report_path) if args.report_path else None,
            cost_tier=args.cost_tier,
        )
    print("WRDS visual report summary")
    for key, value in result.items():
        if key != "plot_paths":
            print(f"  {key}: {value}")
    print("  licensed WRDS raw rows were not read or displayed; aggregate artifacts only.")


if __name__ == "__main__":
    main()
