"""CLI for v1.3.0 WRDS validation/dashboard integration."""

from __future__ import annotations

import argparse

from src.reporting.wrds_validation_dashboard import run_wrds_validation_dashboard_update


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate v1.3.0 WRDS validation/dashboard release artifacts.")
    parser.add_argument("--config", default="configs/wrds_validation_dashboard.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_wrds_validation_dashboard_update(args.config)
    print("v1.3.0 WRDS validation/dashboard update summary")
    print(f"  summary_path: {result['summary_path']}")
    print(f"  cards_path: {result['cards_path']}")
    print(f"  report_path: {result['report_path']}")
    print(f"  release_notes_path: {result['release_notes_path']}")
    print(f"  release_acceptance_path: {result['release_acceptance_path']}")
    print(f"  checklist_path: {result['checklist_path']}")
    print(f"  acceptance_rows: {result['acceptance_rows']}")
    print(f"  acceptance_passed: {result['acceptance_passed']}/{result['acceptance_rows']}")
    print("  licensed WRDS rows were not printed; only aggregate diagnostics were used.")


if __name__ == "__main__":
    main()
