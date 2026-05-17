"""Artifact loading helpers for Week 10 reporting and dashboard pages."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


@dataclass(frozen=True)
class ArtifactSpec:
    name: str
    relative_path: str
    required: bool = False


ARTIFACT_SPECS: tuple[ArtifactSpec, ...] = (
    ArtifactSpec("signal_ic_summary", "data/processed/signals/signal_ic_summary.csv"),
    ArtifactSpec("quintile_spreads", "data/processed/signals/quintile_spreads.csv"),
    ArtifactSpec("signal_missingness", "data/processed/signals/signal_missingness.csv"),
    ArtifactSpec("signal_turnover", "data/processed/signals/signal_turnover.csv"),
    ArtifactSpec("baseline_metrics", "data/processed/backtests/baseline_metrics.csv"),
    ArtifactSpec("cost_tier_metrics", "data/processed/costs_capacity/baseline_metrics_cost_tiers.csv"),
    ArtifactSpec("cost_drag_by_source", "data/processed/costs_capacity/cost_drag_by_source.csv"),
    ArtifactSpec("adv_usage", "data/processed/costs_capacity/adv_usage.csv"),
    ArtifactSpec("capacity_summary", "data/processed/costs_capacity/capacity_summary.csv"),
    ArtifactSpec("capacity_curve", "data/processed/costs_capacity/capacity_curve.csv"),
    ArtifactSpec("optimized_metrics", "data/processed/optimized/optimized_metrics.csv"),
    ArtifactSpec("optimizer_acceptance", "data/processed/optimized/optimizer_acceptance_summary.csv"),
    ArtifactSpec("risk_acceptance", "data/processed/risk/risk_acceptance_summary.csv"),
    ArtifactSpec("risk_performance", "data/processed/risk/risk_performance_summary.csv"),
    ArtifactSpec("tail_risk", "data/processed/risk/tail_risk_summary.csv"),
    ArtifactSpec("var_exceptions", "data/processed/risk/var_exception_summary.csv"),
    ArtifactSpec("factor_attribution", "data/processed/risk/factor_attribution_full_sample.csv"),
    ArtifactSpec("stress_losses", "data/processed/risk/stress_scenario_losses.csv"),
    ArtifactSpec("sector_exposures", "data/processed/risk/sector_exposures.csv"),
    ArtifactSpec("regime_state_summary", "data/processed/regime/regime_state_summary.csv"),
    ArtifactSpec("regime_ablation", "data/processed/regime/regime_overlay_ablation.csv"),
    ArtifactSpec("regime_acceptance", "data/processed/regime/regime_acceptance_summary.csv"),
    ArtifactSpec("momentum_crash_filter", "data/processed/regime/momentum_crash_filter_report.csv"),
    ArtifactSpec("hmm_diagnostic", "data/processed/regime/hmm_diagnostic_report.csv"),
    ArtifactSpec("validation_acceptance", "data/processed/validation/validation_acceptance_summary.csv", required=True),
    ArtifactSpec("validation_subperiod", "data/processed/validation/validation_subperiod_performance.csv"),
    ArtifactSpec("validation_cost_sensitivity", "data/processed/validation/validation_transaction_cost_sensitivity.csv"),
    ArtifactSpec("validation_purged_cv", "data/processed/validation/validation_purged_cv_summary.csv"),
    ArtifactSpec("validation_bootstrap", "data/processed/validation/validation_bootstrap_summary.csv"),
    ArtifactSpec("validation_pbo", "data/processed/validation/validation_pbo_proxy.csv"),
)


def project_root_from(start: str | Path | None = None) -> Path:
    current = Path(start or ".").resolve()
    if current.is_file():
        current = current.parent
    for candidate in [current, *current.parents]:
        if (candidate / "configs").exists() and (candidate / "src").exists():
            return candidate
    return current


def read_csv_safe(path: str | Path, *, parse_dates: Iterable[str] | None = None) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    if p.stat().st_size == 0:
        return pd.DataFrame()
    kwargs = {}
    if parse_dates:
        kwargs["parse_dates"] = list(parse_dates)
    return pd.read_csv(p, **kwargs)


def load_artifacts(project_root: str | Path = ".") -> dict[str, pd.DataFrame]:
    root = project_root_from(project_root)
    return {spec.name: read_csv_safe(root / spec.relative_path) for spec in ARTIFACT_SPECS}


def artifact_catalog(project_root: str | Path = ".") -> pd.DataFrame:
    root = project_root_from(project_root)
    rows = []
    for spec in ARTIFACT_SPECS:
        path = root / spec.relative_path
        rows.append(
            {
                "artifact": spec.name,
                "path": spec.relative_path,
                "required": spec.required,
                "exists": path.exists(),
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }
        )
    return pd.DataFrame(rows)


def first_scalar(df: pd.DataFrame, column: str, default: object = None) -> object:
    if df.empty or column not in df.columns or len(df) == 0:
        return default
    return df[column].iloc[0]


def _bool_series(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "yes"])


def summarize_validation(project_root: str | Path = ".") -> dict[str, object]:
    root = project_root_from(project_root)
    validation = read_csv_safe(root / "data/processed/validation/validation_acceptance_summary.csv")
    pbo = read_csv_safe(root / "data/processed/validation/validation_pbo_proxy.csv")
    if validation.empty:
        return {
            "overall_passed": False,
            "recommended_conclusion": "not_available",
            "passed_dimensions": 0,
            "total_dimensions": 0,
            "pbo_proxy": None,
            "pbo_passed": None,
        }
    passed = _bool_series(validation["passed"]) if "passed" in validation.columns else pd.Series([], dtype=bool)
    pbo_row = validation[validation["dimension"].astype(str).str.contains("pbo", case=False, na=False)] if "dimension" in validation.columns else pd.DataFrame()
    overall = False
    if "overall_validation_gate_passed" in validation.columns:
        overall = bool(_bool_series(validation["overall_validation_gate_passed"]).any())
    return {
        "overall_passed": overall,
        "recommended_conclusion": first_scalar(validation, "recommended_conclusion", "research_observation_only"),
        "passed_dimensions": int(passed.sum()) if len(passed) else 0,
        "total_dimensions": int(len(validation)),
        "pbo_proxy": first_scalar(pbo, "pbo_proxy", None),
        "pbo_passed": None if pbo_row.empty or "passed" not in pbo_row.columns else bool(_bool_series(pbo_row["passed"]).iloc[0]),
    }


def top_rows(df: pd.DataFrame, n: int = 10, columns: list[str] | None = None) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    if columns:
        keep = [c for c in columns if c in out.columns]
        out = out[keep]
    return out.head(n)
