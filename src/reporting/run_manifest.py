"""Run manifest generation for WRDS research outputs."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


DEFAULT_FILES = [
    "data/processed/wrds_portfolio_risk/wrds_portfolio_metrics.csv",
    "data/processed/wrds_portfolio_risk/wrds_portfolio_daily_returns.csv",
    "data/processed/wrds_portfolio_risk/wrds_portfolio_cumulative_wealth.csv",
    "data/processed/wrds_portfolio_risk/wrds_portfolio_rebalance_diagnostics.csv",
    "data/processed/wrds_portfolio_risk/wrds_portfolio_acceptance_summary.csv",
    "data/processed/wrds_portfolio_risk/public_vs_wrds_portfolio_comparison.csv",
    "data/processed/signals_wrds_full/signal_ic_summary.csv",
    "data/processed/signals_wrds_full/wrds_value_quality_coverage.csv",
]

DEFAULT_CONFIGS = [
    "configs/wrds.yaml",
    "configs/wrds_signals.yaml",
    "configs/wrds_portfolio_risk.yaml",
    "configs/wrds_visual_report.yaml",
]


def _git_commit(root: Path) -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except Exception:
        return None


def _sha256(path: Path) -> str | None:
    if not path.exists() or path.is_dir():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _csv_row_count(path: Path) -> int | None:
    if not path.exists() or path.stat().st_size == 0:
        return None
    # Count newlines without loading large CSV files into memory.
    with path.open("rb") as fh:
        lines = sum(block.count(b"\n") for block in iter(lambda: fh.read(1024 * 1024), b""))
    return max(lines - 1, 0)


def _package_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def build_manifest(root: Path, output_path: Path, run_id: str | None = None) -> dict[str, Any]:
    root = root.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for rel in DEFAULT_FILES:
        path = root / rel
        files.append(
            {
                "path": rel,
                "exists": path.exists(),
                "bytes": path.stat().st_size if path.exists() else 0,
                "csv_rows": _csv_row_count(path) if path.suffix.lower() == ".csv" else None,
                "sha256": _sha256(path) if path.exists() and path.stat().st_size <= 20_000_000 else None,
            }
        )

    configs = []
    for rel in DEFAULT_CONFIGS:
        path = root / rel
        configs.append({"path": rel, "exists": path.exists(), "sha256": _sha256(path), "content_keys": sorted(_load_yaml(path).keys())})

    acceptance_path = root / "data/processed/wrds_portfolio_risk/wrds_portfolio_acceptance_summary.csv"
    acceptance = {}
    if acceptance_path.exists():
        acc = pd.read_csv(acceptance_path)
        if "passed" in acc.columns:
            passed = acc["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
            acceptance = {"passed": int(passed), "total": int(len(acc)), "all_passed": bool(passed == len(acc))}

    manifest = {
        "run_id": run_id or f"wrds_review_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(root),
        "git_commit": _git_commit(root),
        "python": {"version": sys.version, "executable": sys.executable, "platform": platform.platform()},
        "packages": {name: _package_version(name) for name in ["pandas", "duckdb", "numpy", "matplotlib", "plotly", "streamlit", "wrds"]},
        "files": files,
        "configs": configs,
        "portfolio_acceptance": acceptance,
        "privacy": {
            "wrds_raw_rows_included": False,
            "licensed_rows_printed": False,
            "note": "Manifest records aggregate artifact metadata only.",
        },
    }
    output_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a reproducibility manifest for WRDS outputs.")
    parser.add_argument("--root", default=".", help="Project root.")
    parser.add_argument("--output", default="data/processed/wrds_manifest/run_manifest.json", help="Output JSON path.")
    parser.add_argument("--run-id", default=None, help="Optional run ID.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest = build_manifest(Path(args.root), Path(args.output), args.run_id)
    print("WRDS run manifest summary")
    print(f"  run_id: {manifest['run_id']}")
    print(f"  output: {args.output}")
    print("  manifest uses aggregate metadata only; no licensed WRDS rows were printed.")


if __name__ == "__main__":
    main()
