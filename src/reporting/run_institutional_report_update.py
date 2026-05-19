"""CLI for generating v1.1.0 institutional report artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.institutional_report import run_institutional_report_update


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate v1.1.0 institutional WRDS report artifacts.")
    parser.add_argument("--config", default="configs/wrds_report.yaml")
    args = parser.parse_args()

    outputs = run_institutional_report_update(Path(args.config))
    print("v1.1.0 institutional report update summary")
    for label, path in outputs.items():
        print(f"  {label}: {path}")
    print("  licensed WRDS rows were not printed; only aggregate diagnostics were used.")


if __name__ == "__main__":
    main()
