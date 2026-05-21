"""CLI entrypoint for aggregate WRDS experiment registry."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.reporting.experiment_registry import run_experiment_registry


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build aggregate experiment registry from experiment output folders.")
    parser.add_argument("--config", default="configs/experiment_registry.yaml")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = run_experiment_registry(Path(args.config))
    print("WRDS experiment registry summary")
    for key, value in result.items():
        print(f"  {key}: {value}")
    print("  licensed WRDS rows were not printed; registry uses aggregate portfolio metrics only.")


if __name__ == "__main__":
    main()
