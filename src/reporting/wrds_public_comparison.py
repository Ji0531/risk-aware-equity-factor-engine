"""Public MVP vs WRDS institutional comparison utilities.

This module intentionally reads only derived artifacts such as signal IC summaries,
coverage tables, and PIT audit counts. It does not print or export licensed WRDS
security-level rows.

The report builder avoids ``DataFrame.to_markdown`` because pandas treats
``tabulate`` as an optional dependency. Keeping the renderer dependency-light
makes CI and fresh environments more reliable.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

try:
    import duckdb
except Exception:  # pragma: no cover - duckdb is expected in the project env
    duckdb = None  # type: ignore[assignment]


@dataclass(frozen=True)
class ComparisonConfig:
    db_path: Path
    public_signal_dir: Path
    wrds_signal_dir_candidates: list[Path]
    output_dir: Path
    min_wrds_value_coverage: float = 0.05
    min_wrds_quality_coverage: float = 0.05
    require_public_ic: bool = True
    require_wrds_ic: bool = True
    require_wrds_pit_no_failures: bool = True


@dataclass(frozen=True)
class ComparisonResult:
    output_dir: Path
    wrds_signal_dir: Path
    panel_rows: int
    ic_rows: int
    acceptance_rows: int
    acceptance_passed: int


def load_config(path: Path) -> ComparisonConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {}) or {}
    acceptance = raw.get("acceptance", {}) or {}
    return ComparisonConfig(
        db_path=Path(paths.get("db_path", "data/processed/research.duckdb")),
        public_signal_dir=Path(paths.get("public_signal_dir", "data/processed/signals")),
        wrds_signal_dir_candidates=[
            Path(p)
            for p in paths.get(
                "wrds_signal_dir_candidates",
                ["data/processed/signals_wrds_full", "data/processed/signals_wrds"],
            )
        ],
        output_dir=Path(paths.get("output_dir", "data/processed/wrds_comparison")),
        min_wrds_value_coverage=float(acceptance.get("min_wrds_value_coverage", 0.05)),
        min_wrds_quality_coverage=float(acceptance.get("min_wrds_quality_coverage", 0.05)),
        require_public_ic=bool(acceptance.get("require_public_ic", True)),
        require_wrds_ic=bool(acceptance.get("require_wrds_ic", True)),
        require_wrds_pit_no_failures=bool(acceptance.get("require_wrds_pit_no_failures", True)),
    )


def read_csv_if_exists(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_csv(path)
    return pd.DataFrame()


def choose_wrds_signal_dir(candidates: list[Path]) -> Path:
    for candidate in candidates:
        if (candidate / "signal_ic_summary.csv").exists():
            return candidate
    # Return first candidate for clearer output paths even if missing.
    return candidates[0] if candidates else Path("data/processed/signals_wrds_full")


def _signal_panel_file(directory: Path) -> Path:
    for name in ["wrds_factor_signals_monthly.csv", "factor_signals_monthly.csv"]:
        path = directory / name
        if path.exists():
            return path
    return directory / "factor_signals_monthly.csv"


def _cell_to_markdown(value: Any) -> str:
    """Render a scalar as a safe markdown-table cell."""
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        # Keep reports readable while preserving enough precision for diagnostics.
        text = f"{value:.6f}"
    else:
        text = str(value)
    return text.replace("|", "\\|").replace("\n", " ")


def dataframe_to_markdown(frame: pd.DataFrame, *, max_rows: int | None = None) -> str:
    """Dependency-light markdown table renderer.

    pandas.DataFrame.to_markdown requires the optional ``tabulate`` package. This
    project keeps comparison reporting dependency-light, so the v1.1 report uses
    a small in-house renderer for aggregate diagnostic tables.
    """
    if frame.empty:
        return "No rows available."

    view = frame.head(max_rows).copy() if max_rows is not None else frame.copy()
    columns = [str(c) for c in view.columns]
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = []
    for _, row in view.iterrows():
        rows.append("| " + " | ".join(_cell_to_markdown(row[col]) for col in view.columns) + " |")
    if max_rows is not None and len(frame) > max_rows:
        rows.append(f"| ... | {' | '.join([''] * (len(columns) - 1))} |")
    return "\n".join([header, separator, *rows])


def build_panel_summary(public_dir: Path, wrds_dir: Path) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for route, directory in [("public_mvp", public_dir), ("wrds_institutional", wrds_dir)]:
        panel = read_csv_if_exists(_signal_panel_file(directory))
        coverage = read_csv_if_exists(directory / "wrds_value_quality_coverage.csv")
        if panel.empty:
            rows.append(
                {
                    "route": route,
                    "signal_rows": 0,
                    "n_signal_dates": 0,
                    "n_securities": 0,
                    "mean_value_coverage": 0.0,
                    "mean_quality_coverage": 0.0,
                    "has_signal_panel": False,
                }
            )
            continue

        value_cov = 0.0
        quality_cov = 0.0
        if not coverage.empty:
            value_cov = float(pd.to_numeric(coverage.get("pct_value"), errors="coerce").mean())
            quality_cov = float(pd.to_numeric(coverage.get("pct_quality"), errors="coerce").mean())
        else:
            value_cov = float(panel.get("value_z", pd.Series(dtype=float)).notna().mean()) if "value_z" in panel.columns else 0.0
            quality_cov = float(panel.get("quality_z", pd.Series(dtype=float)).notna().mean()) if "quality_z" in panel.columns else 0.0

        rows.append(
            {
                "route": route,
                "signal_rows": int(len(panel)),
                "n_signal_dates": int(panel["signal_date"].nunique()) if "signal_date" in panel.columns else 0,
                "n_securities": int(panel["security_id"].nunique()) if "security_id" in panel.columns else 0,
                "mean_value_coverage": value_cov,
                "mean_quality_coverage": quality_cov,
                "has_signal_panel": True,
            }
        )
    return pd.DataFrame(rows)


def build_ic_comparison(public_dir: Path, wrds_dir: Path) -> pd.DataFrame:
    public_ic = read_csv_if_exists(public_dir / "signal_ic_summary.csv")
    wrds_ic = read_csv_if_exists(wrds_dir / "signal_ic_summary.csv")
    if public_ic.empty and wrds_ic.empty:
        return pd.DataFrame()

    key_cols = ["signal", "horizon_months"]
    keep_cols = key_cols + ["pearson_mean", "pearson_t_stat", "rank_ic_mean", "rank_ic_t_stat", "rank_ic_hit_rate", "n_dates", "avg_names"]

    def prep(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
        if df.empty:
            return pd.DataFrame(columns=key_cols)
        cols = [c for c in keep_cols if c in df.columns]
        out = df[cols].copy()
        rename = {c: f"{prefix}_{c}" for c in cols if c not in key_cols}
        return out.rename(columns=rename)

    merged = prep(public_ic, "public").merge(prep(wrds_ic, "wrds"), on=key_cols, how="outer")
    for metric in ["pearson_mean", "rank_ic_mean"]:
        left = f"public_{metric}"
        right = f"wrds_{metric}"
        if left in merged.columns and right in merged.columns:
            merged[f"delta_{metric}"] = pd.to_numeric(merged[right], errors="coerce") - pd.to_numeric(merged[left], errors="coerce")
    return merged.sort_values(key_cols).reset_index(drop=True) if key_cols[0] in merged.columns else merged


def build_pit_audit_summary(db_path: Path) -> pd.DataFrame:
    if duckdb is None or not db_path.exists():
        return pd.DataFrame(columns=["run_id", "source_table", "feature_name", "passed", "n"])
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return con.execute(
            """
            SELECT
                run_id,
                source_table,
                feature_name,
                passed,
                COUNT(*) AS n
            FROM pit_audit_log
            WHERE run_id = 'v1.1_wrds'
               OR source_table = 'fundamentals_pti'
               OR feature_name = 'fundamentals_pti'
            GROUP BY run_id, source_table, feature_name, passed
            ORDER BY run_id, source_table, feature_name, passed DESC
            """
        ).fetchdf()
    finally:
        con.close()


def build_acceptance_summary(
    cfg: ComparisonConfig,
    public_dir: Path,
    wrds_dir: Path,
    panel: pd.DataFrame,
    ic: pd.DataFrame,
    pit: pd.DataFrame,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    public_ic_exists = (public_dir / "signal_ic_summary.csv").exists()
    wrds_ic_exists = (wrds_dir / "signal_ic_summary.csv").exists()
    wrds_panel = panel.loc[panel["route"] == "wrds_institutional"] if not panel.empty and "route" in panel.columns else pd.DataFrame()
    value_cov = float(wrds_panel["mean_value_coverage"].iloc[0]) if not wrds_panel.empty else 0.0
    quality_cov = float(wrds_panel["mean_quality_coverage"].iloc[0]) if not wrds_panel.empty else 0.0

    failed_pit = 0
    if not pit.empty and "passed" in pit.columns:
        passed_str = pit["passed"].astype(str).str.lower()
        failed_pit = int(pit.loc[~passed_str.isin(["true", "1"]), "n"].sum()) if "n" in pit.columns else int((~passed_str.isin(["true", "1"])).sum())

    rows.append({"gate": "public_ic_artifact_exists", "passed": bool(public_ic_exists or not cfg.require_public_ic), "detail": str(public_dir / "signal_ic_summary.csv")})
    rows.append({"gate": "wrds_ic_artifact_exists", "passed": bool(wrds_ic_exists or not cfg.require_wrds_ic), "detail": str(wrds_dir / "signal_ic_summary.csv")})
    rows.append({"gate": "wrds_value_coverage", "passed": bool(value_cov >= cfg.min_wrds_value_coverage), "detail": f"mean_value_coverage={value_cov:.4f}"})
    rows.append({"gate": "wrds_quality_coverage", "passed": bool(quality_cov >= cfg.min_wrds_quality_coverage), "detail": f"mean_quality_coverage={quality_cov:.4f}"})
    rows.append({"gate": "wrds_pit_audit_no_failures", "passed": bool((failed_pit == 0) or not cfg.require_wrds_pit_no_failures), "detail": f"failed_pit_rows={failed_pit}"})
    rows.append({"gate": "ic_comparison_generated", "passed": bool(len(ic) > 0), "detail": f"ic_rows={len(ic)}"})
    return pd.DataFrame(rows)


def build_report(panel: pd.DataFrame, ic: pd.DataFrame, acceptance: pd.DataFrame, pit: pd.DataFrame) -> str:
    passed = int(acceptance["passed"].astype(bool).sum()) if not acceptance.empty else 0
    total = int(len(acceptance))
    lines = [
        "# v1.1 Public-vs-WRDS Institutional Comparison",
        "",
        "This report compares the public MVP route with the WRDS institutional route using only derived diagnostics and aggregate counts.",
        "Licensed WRDS security-level rows are not printed or exported.",
        "",
        f"Acceptance: {passed}/{total} gates passed.",
        "",
        "## Panel summary",
        "",
        dataframe_to_markdown(panel) if not panel.empty else "No panel summary available.",
        "",
        "## Acceptance summary",
        "",
        dataframe_to_markdown(acceptance) if not acceptance.empty else "No acceptance summary available.",
        "",
        "## PIT audit summary",
        "",
        dataframe_to_markdown(pit) if not pit.empty else "No WRDS PIT audit summary available.",
        "",
        "## IC comparison notes",
        "",
        "The WRDS route should be interpreted as stronger institutional evidence only if PIT audit passes and value/quality coverage is non-zero.",
        "Do not describe this as a live-trading or market-beating claim.",
        "",
    ]
    if not ic.empty:
        lines.extend(["First IC comparison rows:", "", dataframe_to_markdown(ic, max_rows=30), ""])
    return "\n".join(lines)


def run_public_vs_wrds_comparison(config_path: Path) -> ComparisonResult:
    cfg = load_config(config_path)
    wrds_dir = choose_wrds_signal_dir(cfg.wrds_signal_dir_candidates)
    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    panel = build_panel_summary(cfg.public_signal_dir, wrds_dir)
    ic = build_ic_comparison(cfg.public_signal_dir, wrds_dir)
    pit = build_pit_audit_summary(cfg.db_path)
    acceptance = build_acceptance_summary(cfg, cfg.public_signal_dir, wrds_dir, panel, ic, pit)
    report = build_report(panel, ic, acceptance, pit)

    panel.to_csv(cfg.output_dir / "public_vs_wrds_panel_summary.csv", index=False)
    ic.to_csv(cfg.output_dir / "public_vs_wrds_ic_comparison.csv", index=False)
    pit.to_csv(cfg.output_dir / "wrds_pit_audit_summary.csv", index=False)
    acceptance.to_csv(cfg.output_dir / "public_vs_wrds_acceptance_summary.csv", index=False)
    (cfg.output_dir / "public_vs_wrds_comparison_report.md").write_text(report, encoding="utf-8")

    return ComparisonResult(
        output_dir=cfg.output_dir,
        wrds_signal_dir=wrds_dir,
        panel_rows=int(len(panel)),
        ic_rows=int(len(ic)),
        acceptance_rows=int(len(acceptance)),
        acceptance_passed=int(acceptance["passed"].astype(bool).sum()) if not acceptance.empty else 0,
    )
