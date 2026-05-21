"""CLI entrypoint for WRDS project safety/reproducibility audit."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.reporting.wrds_project_audit import AuditConfig, FAIL, run_audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run project hygiene, license-safety, and aggregate artifact audit.")
    parser.add_argument("--project-root", default=".", help="Project root directory.")
    parser.add_argument("--db", default=None, help="Optional DuckDB path for count-only integrity checks.")
    parser.add_argument("--portfolio-dir", default="data/processed/wrds_portfolio_risk")
    parser.add_argument("--signal-dir", default="data/processed/signals_wrds_full")
    parser.add_argument("--output-dir", default="docs/audit")
    parser.add_argument("--no-text-scan", action="store_true", help="Skip plaintext secret/local-path scans.")
    parser.add_argument("--fail-on-fail", action="store_true", help="Exit non-zero when any FAIL check is present.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = AuditConfig(
        project_root=Path(args.project_root),
        db_path=Path(args.db) if args.db else None,
        portfolio_dir=Path(args.portfolio_dir),
        signal_dir=Path(args.signal_dir),
        output_dir=Path(args.output_dir),
        scan_text_files=not args.no_text_scan,
    )
    frame, csv_path, md_path = run_audit(cfg)
    counts = frame["status"].value_counts().to_dict() if not frame.empty else {}
    print("WRDS project audit summary")
    print(f"  report: {md_path}")
    print(f"  csv: {csv_path}")
    print(f"  PASS: {counts.get('PASS', 0)}")
    print(f"  WARN: {counts.get('WARN', 0)}")
    print(f"  FAIL: {counts.get('FAIL', 0)}")
    print("  licensed WRDS rows were not printed; database checks are counts only.")
    if args.fail_on_fail and int(counts.get(FAIL, 0)) > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
