"""CLI entry point for v1.4.0 final recruiter packaging."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.final_recruiter_packaging import run_final_recruiter_packaging


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate v1.4.0 final recruiter packaging artifacts.")
    parser.add_argument("--config", default="configs/final_recruiter_packaging.yaml")
    args = parser.parse_args()

    result = run_final_recruiter_packaging(Path(args.config))
    print("v1.4.0 final recruiter packaging summary")
    for key, value in result.items():
        print(f"  {key}: {value}")
    print("  licensed WRDS rows were not printed; only aggregate/report artifacts were used.")


if __name__ == "__main__":
    main()
