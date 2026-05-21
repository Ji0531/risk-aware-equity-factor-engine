"""Aggregate experiment registry for WRDS factor research runs.

This module collects per-experiment aggregate portfolio metrics so that config
experiments can be compared without exposing raw WRDS licensed rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json

import pandas as pd
import yaml


@dataclass(frozen=True)
class ExperimentRegistryConfig:
    experiments_root: Path = Path("data/processed/experiments")
    output_csv: Path = Path("data/processed/experiments/experiment_registry.csv")
    output_report: Path = Path("data/processed/experiments/experiment_registry_report.md")
    default_cost_tier: str = "gross"


def load_config(path: str | Path | None = None) -> ExperimentRegistryConfig:
    if path is None:
        return ExperimentRegistryConfig()
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Experiment registry config not found: {p}")
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {}) or {}
    settings = raw.get("settings", {}) or {}
    return ExperimentRegistryConfig(
        experiments_root=Path(paths.get("experiments_root", "data/processed/experiments")),
        output_csv=Path(paths.get("output_csv", "data/processed/experiments/experiment_registry.csv")),
        output_report=Path(paths.get("output_report", "data/processed/experiments/experiment_registry_report.md")),
        default_cost_tier=str(settings.get("default_cost_tier", "gross")),
    )


def _candidate_metric_paths(exp_dir: Path) -> list[Path]:
    """Return common locations for per-experiment aggregate metrics.

    v1.5 experiment configs write to ``<experiment>/portfolio_risk``. Earlier
    versions of the registry only checked ``wrds_portfolio_risk`` and therefore
    missed successful experiment runs. Keep the older locations for backward
    compatibility and include a shallow fallback for manually named folders.
    """
    candidates = [
        exp_dir / "wrds_portfolio_metrics.csv",
        exp_dir / "outputs" / "wrds_portfolio_metrics.csv",
        exp_dir / "portfolio_risk" / "wrds_portfolio_metrics.csv",
        exp_dir / "wrds_portfolio_risk" / "wrds_portfolio_metrics.csv",
        exp_dir / "portfolio" / "wrds_portfolio_metrics.csv",
    ]
    # Shallow fallback: avoid scanning raw/data-heavy nested trees, but catch
    # common hand-created output subdirectories.
    if exp_dir.exists():
        for child in sorted([p for p in exp_dir.iterdir() if p.is_dir()]):
            path = child / "wrds_portfolio_metrics.csv"
            if path not in candidates:
                candidates.append(path)
    return candidates


def _candidate_acceptance_paths(exp_dir: Path) -> list[Path]:
    candidates = [
        exp_dir / "wrds_portfolio_acceptance_summary.csv",
        exp_dir / "outputs" / "wrds_portfolio_acceptance_summary.csv",
        exp_dir / "portfolio_risk" / "wrds_portfolio_acceptance_summary.csv",
        exp_dir / "wrds_portfolio_risk" / "wrds_portfolio_acceptance_summary.csv",
        exp_dir / "portfolio" / "wrds_portfolio_acceptance_summary.csv",
    ]
    if exp_dir.exists():
        for child in sorted([p for p in exp_dir.iterdir() if p.is_dir()]):
            path = child / "wrds_portfolio_acceptance_summary.csv"
            if path not in candidates:
                candidates.append(path)
    return candidates


def _read_first(paths: list[Path]) -> tuple[pd.DataFrame, Path | None]:
    for path in paths:
        if path.exists() and path.stat().st_size > 0:
            return pd.read_csv(path), path
    return pd.DataFrame(), None


def _read_manifest(exp_dir: Path) -> dict[str, Any]:
    for path in [exp_dir / "run_manifest.json", exp_dir / "manifest.json", exp_dir / "outputs" / "run_manifest.json"]:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                return {}
    return {}


def _acceptance_label(frame: pd.DataFrame) -> str:
    if frame.empty or "passed" not in frame.columns:
        return "NA"
    passed = int(frame["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum())
    return f"{passed}/{len(frame)}"


def _collect_one(exp_dir: Path) -> pd.DataFrame:
    metrics, metrics_path = _read_first(_candidate_metric_paths(exp_dir))
    if metrics.empty:
        return pd.DataFrame()
    acceptance, acceptance_path = _read_first(_candidate_acceptance_paths(exp_dir))
    manifest = _read_manifest(exp_dir)
    out = metrics.copy()
    out.insert(0, "experiment", exp_dir.name)
    out["metrics_path"] = str(metrics_path) if metrics_path else ""
    out["acceptance_path"] = str(acceptance_path) if acceptance_path else ""
    out["acceptance_passed"] = _acceptance_label(acceptance)
    out["run_id_manifest"] = manifest.get("run_id", exp_dir.name)
    out["created_at_manifest"] = manifest.get("created_at", "")
    out["notes"] = manifest.get("notes", "")
    return out


def collect_registry(cfg: ExperimentRegistryConfig) -> pd.DataFrame:
    root = cfg.experiments_root
    if not root.exists():
        return pd.DataFrame()
    frames = []
    for exp_dir in sorted([p for p in root.iterdir() if p.is_dir()]):
        frame = _collect_one(exp_dir)
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return pd.DataFrame()
    registry = pd.concat(frames, ignore_index=True)
    for col in ["annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth", "var_95", "es_95", "var_99", "es_99"]:
        if col in registry.columns:
            registry[col] = pd.to_numeric(registry[col], errors="coerce")
    return registry


def _markdown_table(frame: pd.DataFrame, max_rows: int = 30) -> str:
    if frame.empty:
        return "No rows available."
    view = frame.head(max_rows).copy()
    lines = ["| " + " | ".join(map(str, view.columns)) + " |", "| " + " | ".join(["---"] * len(view.columns)) + " |"]
    for _, row in view.iterrows():
        cells = []
        for col in view.columns:
            val = row[col]
            if isinstance(val, float):
                cells.append(f"{val:.6g}")
            else:
                cells.append(str(val).replace("|", "/").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    if len(frame) > max_rows:
        lines.append(f"\n_Showing first {max_rows} of {len(frame)} rows._")
    return "\n".join(lines)


def build_report(registry: pd.DataFrame, cfg: ExperimentRegistryConfig) -> str:
    lines = [
        "# WRDS Experiment Registry Report",
        "",
        "This report compares aggregate portfolio metrics across experiments. It does not contain raw WRDS licensed rows.",
        "",
    ]
    if registry.empty:
        lines.append("No experiments found. Put each experiment under `data/processed/experiments/<experiment_name>/` with a `wrds_portfolio_metrics.csv` file.")
        return "\n".join(lines) + "\n"

    view = registry.loc[registry.get("cost_tier", "") == cfg.default_cost_tier].copy() if "cost_tier" in registry.columns else registry.copy()
    if not view.empty and "sharpe" in view.columns:
        best = view.sort_values("sharpe", ascending=False).head(20)
        cols = [c for c in ["experiment", "strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth", "acceptance_passed", "notes"] if c in best.columns]
        lines.extend([f"## Top rows by Sharpe ({cfg.default_cost_tier})", "", _markdown_table(best[cols], max_rows=20), ""])
    if not view.empty and "annualized_return" in view.columns:
        best_ret = view.sort_values("annualized_return", ascending=False).head(20)
        cols = [c for c in ["experiment", "strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth", "acceptance_passed", "notes"] if c in best_ret.columns]
        lines.extend([f"## Top rows by annualized return ({cfg.default_cost_tier})", "", _markdown_table(best_ret[cols], max_rows=20), ""])
    lines.extend(["## All registry rows", "", _markdown_table(registry, max_rows=100), ""])
    return "\n".join(lines) + "\n"


def run_experiment_registry(config_path: str | Path | None = None) -> dict[str, Any]:
    cfg = load_config(config_path)
    cfg.output_csv.parent.mkdir(parents=True, exist_ok=True)
    cfg.output_report.parent.mkdir(parents=True, exist_ok=True)
    registry = collect_registry(cfg)
    registry.to_csv(cfg.output_csv, index=False)
    cfg.output_report.write_text(build_report(registry, cfg), encoding="utf-8")
    return {
        "experiments_root": str(cfg.experiments_root),
        "output_csv": str(cfg.output_csv),
        "output_report": str(cfg.output_report),
        "rows": int(len(registry)),
        "experiments": int(registry["experiment"].nunique()) if not registry.empty and "experiment" in registry.columns else 0,
    }
