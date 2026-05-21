"""CLI for aggregate-only WRDS integrity checks."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.wrds_integrity import WrdsIntegrityConfig, load_config, run_wrds_integrity_checks


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run aggregate WRDS data/artifact integrity checks.")
    parser.add_argument("--config", default=None, help="Optional integrity YAML config. Defaults to direct CLI arguments.")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--portfolio-dir", default="data/processed/wrds_portfolio_risk")
    parser.add_argument("--signal-dir", default="data/processed/signals_wrds_full")
    parser.add_argument("--output-dir", default="data/processed/wrds_integrity")
    parser.add_argument("--min-price-rows", type=int, default=100000)
    parser.add_argument("--min-signal-rows", type=int, default=100000)
    parser.add_argument("--min-security-rows", type=int, default=100)
    parser.add_argument("--fail-on-failed", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.config:
        cfg = load_config(Path(args.config))
    else:
        cfg = WrdsIntegrityConfig(
            db_path=Path(args.db),
            wrds_portfolio_dir=Path(args.portfolio_dir),
            wrds_signal_dir=Path(args.signal_dir),
            output_dir=Path(args.output_dir),
            min_price_rows=args.min_price_rows,
            min_signal_rows=args.min_signal_rows,
            min_security_rows=args.min_security_rows,
        )
    result = run_wrds_integrity_checks(cfg)
    print("WRDS integrity check summary")
    print(f"  checks_passed: {result['checks_passed']}/{result['checks_total']}")
    print(f"  summary_path: {result['summary_path']}")
    print(f"  report_path: {result['report_path']}")
    print("  licensed WRDS raw rows were not printed; only aggregate counts were used.")
    if args.fail_on_failed and int(result["checks_passed"]) < int(result["checks_total"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
