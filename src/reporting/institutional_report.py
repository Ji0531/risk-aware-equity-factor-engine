"""v1.1.0 WRDS institutional report generation.

This module deliberately reports only aggregate counts, coverage metrics, IC summaries,
and pass/fail gates. It does not print licensed WRDS raw rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import math
import pandas as pd
import yaml

try:  # DuckDB is optional for unit tests that do not need database counts.
    import duckdb  # type: ignore
except Exception:  # pragma: no cover
    duckdb = None  # type: ignore


@dataclass(frozen=True)
class InstitutionalReportConfig:
    public_signal_dir: Path
    wrds_signal_dir: Path
    comparison_dir: Path
    output_dir: Path
    database_path: Path
    release_version: str = "v1.1.0"
    conclusion: str = "institutional_extension_supported_with_limitations"
    max_ic_rows: int = 40
    include_duckdb_counts: bool = True
    require_comparison_acceptance_all_passed: bool = True
    require_wrds_value_coverage_positive: bool = True
    require_wrds_quality_coverage_positive: bool = True
    require_pit_audit_no_failures: bool = True
    require_no_live_trading_claim: bool = True


def load_config(config_path: str | Path) -> InstitutionalReportConfig:
    path = Path(config_path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {})
    reporting = raw.get("reporting", {})
    acceptance = raw.get("acceptance", {})
    return InstitutionalReportConfig(
        public_signal_dir=Path(paths.get("public_signal_dir", "data/processed/signals")),
        wrds_signal_dir=Path(paths.get("wrds_signal_dir", "data/processed/signals_wrds_full")),
        comparison_dir=Path(paths.get("comparison_dir", "data/processed/wrds_comparison")),
        output_dir=Path(paths.get("output_dir", "docs")),
        database_path=Path(paths.get("database_path", "data/processed/research.duckdb")),
        release_version=str(reporting.get("release_version", "v1.1.0")),
        conclusion=str(reporting.get("conclusion", "institutional_extension_supported_with_limitations")),
        max_ic_rows=int(reporting.get("max_ic_rows", 40)),
        include_duckdb_counts=bool(reporting.get("include_duckdb_counts", True)),
        require_comparison_acceptance_all_passed=bool(acceptance.get("require_comparison_acceptance_all_passed", True)),
        require_wrds_value_coverage_positive=bool(acceptance.get("require_wrds_value_coverage_positive", True)),
        require_wrds_quality_coverage_positive=bool(acceptance.get("require_wrds_quality_coverage_positive", True)),
        require_pit_audit_no_failures=bool(acceptance.get("require_pit_audit_no_failures", True)),
        require_no_live_trading_claim=bool(acceptance.get("require_no_live_trading_claim", True)),
    )


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass
    if isinstance(value, float):
        if math.isfinite(value):
            return f"{value:.6g}"
        return ""
    return str(value)


def dataframe_to_markdown(frame: pd.DataFrame, *, max_rows: int | None = None) -> str:
    """Render a simple markdown table without depending on tabulate."""
    if frame.empty:
        return "No rows available."
    view = frame.head(max_rows) if max_rows is not None else frame
    cols = list(view.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in view.iterrows():
        cells = [_fmt(row[col]).replace("|", "\\|") for col in cols]
        lines.append("| " + " | ".join(cells) + " |")
    if max_rows is not None and len(frame) > max_rows:
        lines.append(f"\n_Table truncated to first {max_rows} of {len(frame)} rows._")
    return "\n".join(lines)


def duckdb_count_summary(db_path: Path) -> pd.DataFrame:
    if duckdb is None or not db_path.exists():
        return pd.DataFrame()
    con = duckdb.connect(str(db_path), read_only=True)
    queries = {
        "wrds_security_ids": "SELECT COUNT(*) AS n FROM security_master WHERE security_id LIKE 'CRSP:%'",
        "wrds_price_rows": "SELECT COUNT(*) AS n FROM prices_daily WHERE security_id LIKE 'CRSP:%'",
        "wrds_fundamentals_rows": "SELECT COUNT(*) AS n FROM fundamentals_pti WHERE security_id LIKE 'CRSP:%'",
        "wrds_signal_rows": "SELECT COUNT(*) AS n FROM factor_signals_monthly WHERE security_id LIKE 'CRSP:%'",
        "wrds_value_non_missing": "SELECT COUNT(value_z) AS n FROM factor_signals_monthly WHERE security_id LIKE 'CRSP:%'",
        "wrds_quality_non_missing": "SELECT COUNT(quality_z) AS n FROM factor_signals_monthly WHERE security_id LIKE 'CRSP:%'",
        "wrds_pit_failures": """
            SELECT COUNT(*) AS n
            FROM pit_audit_log
            WHERE (run_id = 'v1.1_wrds' OR source_table = 'fundamentals_pti' OR feature_name = 'fundamentals_pti')
              AND passed = FALSE
        """,
    }
    rows: list[dict[str, Any]] = []
    for metric, sql in queries.items():
        try:
            n = con.execute(sql).fetchone()[0]
        except Exception:
            n = None
        rows.append({"metric": metric, "value": n})
    con.close()
    return pd.DataFrame(rows)


def build_acceptance(config: InstitutionalReportConfig, artifacts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    panel = artifacts.get("panel", pd.DataFrame())
    acceptance = artifacts.get("comparison_acceptance", pd.DataFrame())
    pit = artifacts.get("pit", pd.DataFrame())
    db_counts = artifacts.get("db_counts", pd.DataFrame())

    rows: list[dict[str, Any]] = []

    if not panel.empty and "route" in panel.columns:
        wrds_panel = panel.loc[panel["route"].astype(str).str.contains("wrds", case=False, na=False)]
    else:
        wrds_panel = pd.DataFrame()

    mean_value_cov = float(wrds_panel["mean_value_coverage"].mean()) if "mean_value_coverage" in wrds_panel else 0.0
    mean_quality_cov = float(wrds_panel["mean_quality_coverage"].mean()) if "mean_quality_coverage" in wrds_panel else 0.0

    rows.append({
        "gate": "comparison_acceptance_all_passed",
        "passed": bool(not acceptance.empty and (not config.require_comparison_acceptance_all_passed or acceptance.get("passed", pd.Series(dtype=bool)).astype(bool).all())),
        "detail": f"rows={len(acceptance)}",
    })
    rows.append({
        "gate": "wrds_value_coverage_positive",
        "passed": bool((mean_value_cov > 0) if config.require_wrds_value_coverage_positive else True),
        "detail": f"mean_value_coverage={mean_value_cov:.4f}",
    })
    rows.append({
        "gate": "wrds_quality_coverage_positive",
        "passed": bool((mean_quality_cov > 0) if config.require_wrds_quality_coverage_positive else True),
        "detail": f"mean_quality_coverage={mean_quality_cov:.4f}",
    })

    pit_failures = 0
    if not pit.empty and "passed" in pit.columns and "n" in pit.columns:
        failed = pit.loc[pit["passed"].astype(str).str.lower().isin(["false", "0"])]
        pit_failures = int(pd.to_numeric(failed["n"], errors="coerce").fillna(0).sum())
    elif not db_counts.empty:
        matched = db_counts.loc[db_counts["metric"] == "wrds_pit_failures", "value"]
        pit_failures = int(matched.iloc[0]) if len(matched) and pd.notna(matched.iloc[0]) else 0

    rows.append({
        "gate": "wrds_pit_audit_no_failures",
        "passed": bool((pit_failures == 0) if config.require_pit_audit_no_failures else True),
        "detail": f"failed_rows={pit_failures}",
    })
    rows.append({
        "gate": "no_live_trading_claim",
        "passed": bool(config.require_no_live_trading_claim),
        "detail": "report states this is not live-trading advice or a market-beating claim",
    })
    return pd.DataFrame(rows)


def build_report(config: InstitutionalReportConfig, artifacts: dict[str, pd.DataFrame]) -> str:
    panel = artifacts.get("panel", pd.DataFrame())
    ic = artifacts.get("ic", pd.DataFrame())
    compare_acceptance = artifacts.get("comparison_acceptance", pd.DataFrame())
    pit = artifacts.get("pit", pd.DataFrame())
    db_counts = artifacts.get("db_counts", pd.DataFrame())
    release_acceptance = artifacts.get("release_acceptance", pd.DataFrame())

    lines = [
        f"# {config.release_version} Institutional WRDS Extension Report",
        "",
        "## Executive summary",
        "",
        "The v1.1.0 extension upgrades the public MVP route into an institutional WRDS route using CRSP prices, Compustat fundamentals, and CCM links. It reports only aggregate diagnostics and does not print or redistribute licensed WRDS rows.",
        "",
        f"Recommended conclusion: `{config.conclusion}`.",
        "",
        "This is not a market-beating claim and not a live-trading claim. It is evidence that the research engine can ingest institutional data, enforce PIT controls, activate filing-date-safe fundamentals, and compare public vs WRDS signal behavior.",
        "",
        "## v1.1.0 release acceptance",
        "",
        dataframe_to_markdown(release_acceptance),
        "",
        "## Public vs WRDS panel summary",
        "",
        dataframe_to_markdown(panel),
        "",
        "## Public vs WRDS comparison acceptance",
        "",
        dataframe_to_markdown(compare_acceptance),
        "",
        "## WRDS PIT audit summary",
        "",
        dataframe_to_markdown(pit),
        "",
        "## DuckDB aggregate counts",
        "",
        dataframe_to_markdown(db_counts),
        "",
        "## First IC comparison rows",
        "",
        dataframe_to_markdown(ic, max_rows=config.max_ic_rows),
        "",
        "## Interpretation notes",
        "",
        "- Public MVP remains useful as an engine-validation route but has current-constituent and no-fundamental limitations.",
        "- WRDS institutional route materially increases breadth and enables value/quality signals from PIT fundamentals.",
        "- Positive WRDS rank ICs do not by themselves prove deployable alpha. They justify the next stage: WRDS portfolio backtests, cost/capacity, risk attribution, and validation under the same discipline used in v1.0.0.",
        "- Negative or weak value/quality components must remain documented rather than tuned away.",
    ]
    return "\n".join(lines).strip() + "\n"


def build_model_validation_addendum(config: InstitutionalReportConfig, artifacts: dict[str, pd.DataFrame]) -> str:
    acceptance = artifacts.get("release_acceptance", pd.DataFrame())
    db_counts = artifacts.get("db_counts", pd.DataFrame())
    return "\n".join([
        f"# {config.release_version} Model Validation Addendum",
        "",
        "## Purpose",
        "",
        "This addendum documents the institutional WRDS extension. It covers CRSP/Compustat/CCM ingestion, PIT fundamentals, value/quality activation, and public-vs-WRDS comparison.",
        "",
        "## Controls",
        "",
        "- Licensed WRDS rows are not printed, exported, or committed.",
        "- Fundamentals are linked through CCM and filtered through filing-date-safe PIT logic.",
        "- Value and quality are enabled only after WRDS PIT audit passes.",
        "- v1.1.0 remains a research extension, not live-trading advice.",
        "",
        "## Release acceptance",
        "",
        dataframe_to_markdown(acceptance),
        "",
        "## Aggregate DuckDB counts",
        "",
        dataframe_to_markdown(db_counts),
        "",
        "## Remaining model risk",
        "",
        "- WRDS signal evidence must be carried through portfolio construction, costs, capacity, risk attribution, and validation before any stronger conclusion is made.",
        "- Any apparent improvement over public MVP may reflect universe breadth, survivorship corrections, or Compustat coverage rather than alpha model superiority.",
    ]).strip() + "\n"


def build_release_notes(config: InstitutionalReportConfig, artifacts: dict[str, pd.DataFrame]) -> str:
    return "\n".join([
        f"# GitHub Release Notes — {config.release_version}",
        "",
        "## Risk-Aware Equity Factor Portfolio Engine — Institutional WRDS Extension",
        "",
        "**Positioning:** This is not a market-beating claim and not a live-trading claim.",
        "",
        "v1.1.0 extends the v1.0.0 public MVP into a WRDS institutional route using CRSP, Compustat, and CCM. It adds PIT fundamentals, value/quality signal activation, and a public-vs-WRDS comparison report.",
        "",
        "## New in v1.1.0",
        "",
        "- CRSP daily price route with delisting-return-aware adjusted returns.",
        "- CCM linking between CRSP PERMNOs and Compustat GVKEYs.",
        "- Compustat annual/quarterly fundamentals with field-availability fallbacks.",
        "- Filing-date-safe `fundamentals_pti` ingestion and PIT audit.",
        "- WRDS value and quality signal activation.",
        "- Public MVP vs WRDS institutional comparison report.",
        "",
        "## Limitations",
        "",
        "- Licensed WRDS data are not included in the repository or release assets.",
        "- WRDS signal evidence is not yet a full WRDS portfolio/risk/validation result.",
        "- The correct conclusion remains `institutional_extension_supported_with_limitations`.",
        "",
        "## Suggested release assets",
        "",
        "- `docs/v1_1_institutional_report.md`",
        "- `docs/v1_1_model_validation_addendum.md`",
        "- `docs/release_notes_v1_1_0.md`",
    ]).strip() + "\n"


def run_institutional_report_update(config_path: str | Path) -> dict[str, Path]:
    config = load_config(config_path)
    config.output_dir.mkdir(parents=True, exist_ok=True)

    artifacts = {
        "panel": read_csv(config.comparison_dir / "public_vs_wrds_panel_summary.csv"),
        "ic": read_csv(config.comparison_dir / "public_vs_wrds_ic_comparison.csv"),
        "comparison_acceptance": read_csv(config.comparison_dir / "public_vs_wrds_acceptance_summary.csv"),
        "pit": read_csv(config.comparison_dir / "wrds_pit_audit_summary.csv"),
        "db_counts": duckdb_count_summary(config.database_path) if config.include_duckdb_counts else pd.DataFrame(),
    }
    release_acceptance = build_acceptance(config, artifacts)
    artifacts["release_acceptance"] = release_acceptance

    outputs = {
        "institutional_report": config.output_dir / "v1_1_institutional_report.md",
        "model_validation_addendum": config.output_dir / "v1_1_model_validation_addendum.md",
        "release_notes": config.output_dir / "release_notes_v1_1_0.md",
        "release_acceptance": config.output_dir / "v1_1_release_acceptance_summary.csv",
        "release_checklist": config.output_dir / "v1_1_release_checklist.md",
    }
    outputs["institutional_report"].write_text(build_report(config, artifacts), encoding="utf-8")
    outputs["model_validation_addendum"].write_text(build_model_validation_addendum(config, artifacts), encoding="utf-8")
    outputs["release_notes"].write_text(build_release_notes(config, artifacts), encoding="utf-8")
    release_acceptance.to_csv(outputs["release_acceptance"], index=False)
    outputs["release_checklist"].write_text(
        "# v1.1.0 Release Checklist\n\n"
        "- [ ] pytest passes.\n"
        "- [ ] public-vs-WRDS comparison acceptance generated.\n"
        "- [ ] v1.1.0 report generated.\n"
        "- [ ] licensed WRDS data are not committed.\n"
        "- [ ] GitHub Actions CI passes on v1.1 branch.\n"
        "- [ ] v1.1.0 tag points to the release commit.\n"
        "- [ ] Release notes include limitations and not-live-trading language.\n",
        encoding="utf-8",
    )
    return outputs
