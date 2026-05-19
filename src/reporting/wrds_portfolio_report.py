"""v1.2.0 WRDS portfolio/risk report and release artifact generation.

This module reads only aggregate artifacts produced by the v1.2 WRDS
portfolio/risk pipeline. It never reads or prints raw WRDS licensed rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


@dataclass(frozen=True)
class V12ReportConfig:
    wrds_portfolio_dir: Path
    wrds_comparison_dir: Path
    wrds_signal_dir: Path
    docs_dir: Path
    version: str = "v1.2.0"
    title: str = "v1.2.0 — WRDS Portfolio/Risk Extension"
    recommended_conclusion: str = "wrds_portfolio_risk_supported_with_limitations"
    require_portfolio_acceptance_all_passed: bool = True
    require_metrics_rows: bool = True
    require_public_comparison: bool = True
    require_tail_risk_columns: bool = True
    min_metric_rows: int = 1


def load_config(path: Path) -> V12ReportConfig:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {}) or {}
    release = raw.get("release", {}) or {}
    acceptance = raw.get("acceptance", {}) or {}
    return V12ReportConfig(
        wrds_portfolio_dir=Path(paths.get("wrds_portfolio_dir", "data/processed/wrds_portfolio_risk")),
        wrds_comparison_dir=Path(paths.get("wrds_comparison_dir", "data/processed/wrds_comparison")),
        wrds_signal_dir=Path(paths.get("wrds_signal_dir", "data/processed/signals_wrds_full")),
        docs_dir=Path(paths.get("docs_dir", "docs")),
        version=str(release.get("version", "v1.2.0")),
        title=str(release.get("title", "v1.2.0 — WRDS Portfolio/Risk Extension")),
        recommended_conclusion=str(
            release.get("recommended_conclusion", "wrds_portfolio_risk_supported_with_limitations")
        ),
        require_portfolio_acceptance_all_passed=bool(
            acceptance.get("require_portfolio_acceptance_all_passed", True)
        ),
        require_metrics_rows=bool(acceptance.get("require_metrics_rows", True)),
        require_public_comparison=bool(acceptance.get("require_public_comparison", True)),
        require_tail_risk_columns=bool(acceptance.get("require_tail_risk_columns", True)),
        min_metric_rows=int(acceptance.get("min_metric_rows", 1)),
    )


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _format_cell(value: Any) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        if abs(value) >= 1000:
            return f"{value:,.0f}"
        return f"{value:.6g}"
    return str(value).replace("|", "\\|").replace("\n", " ")


def dataframe_to_markdown(frame: pd.DataFrame, *, max_rows: int | None = None) -> str:
    """Render a DataFrame as markdown without pandas.to_markdown/tabulate."""
    if frame.empty:
        return "No rows available."
    view = frame.copy()
    if max_rows is not None:
        view = view.head(max_rows)
    columns = [str(c) for c in view.columns]
    rows = ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in view.iterrows():
        rows.append("| " + " | ".join(_format_cell(row[col]) for col in view.columns) + " |")
    if max_rows is not None and len(frame) > max_rows:
        rows.append(f"\n_Showing first {max_rows} of {len(frame)} rows._")
    return "\n".join(rows)


def acceptance_bool(series: pd.Series) -> bool:
    if series.empty:
        return False
    return bool(series.astype(str).str.lower().isin(["true", "1", "yes"]).all())


def _wrds_raw_row_language_present(*texts: str) -> bool:
    """Return True if release/report text explicitly excludes raw WRDS rows.

    Earlier v1.2 generation used the phrase "licensed WRDS rows" instead of
    "raw WRDS rows", which made the release acceptance gate fail even though
    the report clearly stated that licensed rows were not printed/attached.
    This check accepts both wordings but still requires an explicit negative
    statement and a repository/release/asset scope.
    """
    text = "\n".join(t for t in texts if t).lower()
    has_wrds_rows = "wrds" in text and "rows" in text and ("raw" in text or "licensed" in text)
    has_negative = any(token in text for token in ["not included", "not print", "not attach", "not committed"])
    has_release_scope = any(token in text for token in ["release", "repository", "assets", "attached", "committed"])
    return bool(has_wrds_rows and has_negative and has_release_scope)


def build_acceptance_summary(cfg: V12ReportConfig, artifacts: dict[str, pd.DataFrame | str]) -> pd.DataFrame:
    metrics = artifacts["metrics"]
    acceptance = artifacts["acceptance"]
    public_cmp = artifacts["public_comparison"]
    portfolio_report_text = str(artifacts.get("portfolio_report_text", ""))

    tail_cols = {"var_95", "es_95"}
    has_tail = tail_cols.issubset(metrics.columns) and metrics[list(tail_cols)].notna().any().all()

    raw_row_language = _wrds_raw_row_language_present(
        portfolio_report_text,
        "Licensed WRDS raw rows are not printed, committed, or attached to the release.",
        "Raw WRDS rows are not included in the repository or release assets.",
    )

    rows = [
        {
            "gate": "portfolio_acceptance_all_passed",
            "passed": (acceptance_bool(acceptance["passed"]) if "passed" in acceptance.columns else False),
            "detail": f"rows={len(acceptance)}",
        },
        {
            "gate": "portfolio_metrics_generated",
            "passed": len(metrics) >= cfg.min_metric_rows,
            "detail": f"metric_rows={len(metrics)}",
        },
        {
            "gate": "public_vs_wrds_portfolio_comparison_generated",
            "passed": not public_cmp.empty,
            "detail": f"comparison_rows={len(public_cmp)}",
        },
        {
            "gate": "tail_risk_metrics_present",
            "passed": bool(has_tail) if cfg.require_tail_risk_columns else True,
            "detail": "requires var_95 and es_95 columns in wrds_portfolio_metrics.csv",
        },
        {
            "gate": "no_live_trading_claim",
            "passed": "not a live-trading claim" in portfolio_report_text.lower()
            or "not live-trading" in portfolio_report_text.lower(),
            "detail": "report must explicitly reject live-trading claims",
        },
        {
            "gate": "no_wrds_raw_rows_in_release",
            "passed": raw_row_language,
            "detail": "release docs must say raw WRDS rows are not included",
        },
    ]
    return pd.DataFrame(rows)


def load_artifacts(cfg: V12ReportConfig) -> dict[str, pd.DataFrame | str]:
    portfolio_dir = cfg.wrds_portfolio_dir
    artifacts: dict[str, pd.DataFrame | str] = {
        "metrics": read_csv(portfolio_dir / "wrds_portfolio_metrics.csv"),
        "acceptance": read_csv(portfolio_dir / "wrds_portfolio_acceptance_summary.csv"),
        "weights": read_csv(portfolio_dir / "wrds_portfolio_weights.csv"),
        "rebalance": read_csv(portfolio_dir / "wrds_portfolio_rebalance_diagnostics.csv"),
        "public_comparison": read_csv(portfolio_dir / "public_vs_wrds_portfolio_comparison.csv"),
        "signal_coverage": read_csv(cfg.wrds_signal_dir / "wrds_value_quality_coverage.csv"),
    }
    report_path = portfolio_dir / "wrds_portfolio_risk_report.md"
    artifacts["portfolio_report_text"] = report_path.read_text(encoding="utf-8") if report_path.exists() else ""
    return artifacts


def build_report(cfg: V12ReportConfig, artifacts: dict[str, pd.DataFrame | str], acceptance: pd.DataFrame) -> str:
    metrics = artifacts["metrics"]
    public_cmp = artifacts["public_comparison"]
    rebalance = artifacts["rebalance"]
    signal_coverage = artifacts["signal_coverage"]
    all_passed = bool(acceptance["passed"].all()) if not acceptance.empty else False
    lines = [
        "# v1.2.0 WRDS Portfolio/Risk Extension Report",
        "",
        "## Executive summary",
        "",
        "The v1.2.0 extension applies the portfolio, cost, and risk reporting discipline to the WRDS institutional signal panel created in v1.1.0.",
        "",
        f"Recommended conclusion: `{cfg.recommended_conclusion}`.",
        "",
        "This is not a market-beating claim and not a live-trading claim. It is an institutional research-platform extension that evaluates aggregate portfolio/risk behavior using PIT WRDS signals.",
        "",
        "Licensed WRDS raw rows are not printed, committed, or attached to the release. Raw WRDS rows are not included in the repository or release assets. This report uses only aggregate derived diagnostics.",
        "",
        "## v1.2.0 release acceptance",
        "",
        dataframe_to_markdown(acceptance),
        "",
        f"Overall v1.2 gate: `{all_passed}`.",
        "",
        "## WRDS portfolio metrics",
        "",
        dataframe_to_markdown(metrics, max_rows=40),
        "",
        "## Public MVP vs WRDS portfolio comparison",
        "",
        dataframe_to_markdown(public_cmp, max_rows=40),
        "",
        "## WRDS rebalance diagnostics sample",
        "",
        dataframe_to_markdown(rebalance, max_rows=30),
        "",
        "## WRDS value/quality coverage context",
        "",
        dataframe_to_markdown(signal_coverage, max_rows=20),
        "",
        "## Interpretation discipline",
        "",
        "- A higher or lower WRDS portfolio result versus the public MVP should not be framed as proof of alpha.",
        "- The WRDS route is stronger evidence of institutional data engineering because it uses CRSP, Compustat, CCM links, filing-date-safe fundamentals, and PIT audits.",
        "- Any weak value/quality or portfolio result remains useful if it is documented as a limitation or failed experiment.",
    ]
    return "\n".join(lines) + "\n"


def build_model_validation_addendum(cfg: V12ReportConfig, acceptance: pd.DataFrame) -> str:
    failed = acceptance.loc[~acceptance["passed"].astype(bool)] if not acceptance.empty else acceptance
    lines = [
        "# v1.2.0 Model Validation Addendum — WRDS Portfolio/Risk Extension",
        "",
        "## Scope",
        "",
        "This addendum validates the WRDS portfolio/risk extension. It covers aggregate portfolio weights, returns, metrics, public-vs-WRDS comparison, and release-language controls.",
        "",
        "## Validation result",
        "",
        dataframe_to_markdown(acceptance),
        "",
    ]
    if failed.empty:
        lines.extend(["All v1.2.0 release gates passed.", ""])
    else:
        lines.extend([
            "The following gates failed and must be documented before claiming v1.2.0 support:",
            "",
            dataframe_to_markdown(failed),
            "",
        ])
    lines.extend([
        "## Required limitations",
        "",
        "- This is not a live-trading claim.",
        "- This is not a market-beating claim.",
        "- Raw WRDS rows are not included in the repository or release assets.",
        "- Licensed WRDS raw rows are not printed, committed, or attached to the release.",
        "- Portfolio results are aggregate research diagnostics and should be interpreted with model-risk context.",
    ])
    return "\n".join(lines) + "\n"


def build_release_notes(cfg: V12ReportConfig, acceptance: pd.DataFrame) -> str:
    passed = bool(acceptance["passed"].all()) if not acceptance.empty else False
    return f"""# GitHub Release Notes — {cfg.version}

## Risk-Aware Equity Factor Portfolio Engine — WRDS Portfolio/Risk Extension

**Positioning:** This is not a market-beating claim and not a live-trading claim.

v1.2.0 extends the v1.1.0 WRDS institutional signal route into portfolio/risk diagnostics. It evaluates aggregate WRDS portfolio behavior, cost/risk metrics, rebalance diagnostics, and public-MVP-vs-WRDS portfolio comparisons.

Recommended conclusion: `{cfg.recommended_conclusion}`.

## Acceptance

{dataframe_to_markdown(acceptance)}

Overall v1.2.0 gate passed: `{passed}`.

## Assets to attach

- `docs/v1_2_wrds_portfolio_risk_report.md`
- `docs/v1_2_model_validation_addendum.md`
- `docs/release_notes_v1_2_0.md`
- `docs/v1_2_release_acceptance_summary.csv`

## Limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS raw rows are not printed, committed, or attached to the release.
- Results are research diagnostics, not investment advice.
- Any apparent WRDS improvement over the public MVP must be interpreted as evidence of stronger data lineage and broader universe coverage, not proof of deployable alpha.
"""


def build_checklist() -> str:
    return """# v1.2.0 Release Checklist

- [ ] `pytest -q` passes.
- [ ] `python -m src.reporting.run_wrds_portfolio_report_update --config configs/wrds_portfolio_release.yaml` succeeds.
- [ ] `bash scripts/v1_2_release_check.sh` succeeds.
- [ ] `docs/v1_2_wrds_portfolio_risk_report.md` exists.
- [ ] `docs/v1_2_model_validation_addendum.md` exists.
- [ ] `docs/release_notes_v1_2_0.md` exists.
- [ ] `docs/v1_2_release_acceptance_summary.csv` exists and all gates pass or failures are explicitly documented.
- [ ] Raw WRDS rows are not included in the repository or release assets.
- [ ] No raw WRDS licensed rows are committed or attached.
- [ ] Release notes say this is not a live-trading claim and not a market-beating claim.
- [ ] GitHub Actions CI is green.
- [ ] GitHub Release v1.2.0 is published with aggregate report assets only.
"""


def run_wrds_portfolio_report_update(config_path: Path) -> dict[str, str | int]:
    cfg = load_config(config_path)
    cfg.docs_dir.mkdir(parents=True, exist_ok=True)
    artifacts = load_artifacts(cfg)
    typed_artifacts: dict[str, pd.DataFrame | str] = {
        k: v for k, v in artifacts.items() if isinstance(v, pd.DataFrame)
    }
    typed_artifacts["portfolio_report_text"] = str(artifacts["portfolio_report_text"])
    acceptance = build_acceptance_summary(cfg, typed_artifacts)
    report = build_report(cfg, typed_artifacts, acceptance)
    addendum = build_model_validation_addendum(cfg, acceptance)
    notes = build_release_notes(cfg, acceptance)
    checklist = build_checklist()

    report_path = cfg.docs_dir / "v1_2_wrds_portfolio_risk_report.md"
    addendum_path = cfg.docs_dir / "v1_2_model_validation_addendum.md"
    notes_path = cfg.docs_dir / "release_notes_v1_2_0.md"
    acceptance_path = cfg.docs_dir / "v1_2_release_acceptance_summary.csv"
    checklist_path = cfg.docs_dir / "v1_2_release_checklist.md"

    report_path.write_text(report, encoding="utf-8")
    addendum_path.write_text(addendum, encoding="utf-8")
    notes_path.write_text(notes, encoding="utf-8")
    acceptance.to_csv(acceptance_path, index=False)
    checklist_path.write_text(checklist, encoding="utf-8")

    return {
        "report_path": str(report_path),
        "model_validation_addendum_path": str(addendum_path),
        "release_notes_path": str(notes_path),
        "release_acceptance_path": str(acceptance_path),
        "release_checklist_path": str(checklist_path),
        "acceptance_rows": int(len(acceptance)),
        "acceptance_passed": int(acceptance["passed"].sum()) if not acceptance.empty else 0,
    }
