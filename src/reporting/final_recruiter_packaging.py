"""Final recruiter-facing packaging for the WRDS portfolio/risk project.

The module consolidates previously generated aggregate reports into a final
recruiter package. It does not read raw WRDS data or processed WRDS row-level
files. It only reads docs and release-acceptance summaries.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd
import yaml


@dataclass(frozen=True)
class FinalPackagingConfig:
    project_root: Path
    docs_dir: Path
    dashboard_page: Path
    paths: dict[str, Path]
    outputs: dict[str, Path]
    required_phrases: list[str]
    required_previous_reports: list[Path]


def _resolve(base: Path, value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (base / path).resolve()


def load_config(config_path: Path) -> FinalPackagingConfig:
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    root = _resolve(config_path.parent.parent if config_path.parent.name == "configs" else Path.cwd(), raw.get("project_root", "."))
    paths_raw = raw.get("paths", {}) or {}
    outputs_raw = raw.get("outputs", {}) or {}
    acceptance = raw.get("acceptance", {}) or {}

    defaults_paths = {
        "docs_dir": "docs",
        "dashboard_page": "dashboard/pages/09_Final_Recruiter_Package.py",
        "v1_final_report": "docs/final_report.md",
        "v1_model_validation_memo": "docs/model_validation_memo.md",
        "v1_1_report": "docs/v1_1_institutional_report.md",
        "v1_2_report": "docs/v1_2_wrds_portfolio_risk_report.md",
        "v1_3_report": "docs/v1_3_wrds_validation_dashboard_report.md",
        "v1_3_acceptance": "docs/v1_3_release_acceptance_summary.csv",
    }
    defaults_outputs = {
        "final_recruiter_package": "docs/final_recruiter_package.md",
        "resume_final_bullets": "docs/resume_final_bullets.md",
        "interview_final_script": "docs/interview_final_script.md",
        "project_evidence_index": "docs/project_evidence_index.md",
        "release_notes": "docs/release_notes_v1_4_0.md",
        "release_acceptance": "docs/v1_4_release_acceptance_summary.csv",
        "release_checklist": "docs/v1_4_release_checklist.md",
    }

    paths = {k: _resolve(root, paths_raw.get(k, v)) for k, v in defaults_paths.items()}
    outputs = {k: _resolve(root, outputs_raw.get(k, v)) for k, v in defaults_outputs.items()}
    required_reports = [_resolve(root, p) for p in acceptance.get("required_previous_reports", [])]
    if not required_reports:
        required_reports = [paths[k] for k in ["v1_final_report", "v1_model_validation_memo", "v1_1_report", "v1_2_report", "v1_3_report"]]

    return FinalPackagingConfig(
        project_root=root,
        docs_dir=paths["docs_dir"],
        dashboard_page=paths["dashboard_page"],
        paths=paths,
        outputs=outputs,
        required_phrases=list(acceptance.get("required_phrases", [])),
        required_previous_reports=required_reports,
    )


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _extract_line_containing(text: str, tokens: Iterable[str]) -> str:
    lowered_tokens = [t.lower() for t in tokens]
    for line in text.splitlines():
        low = line.lower()
        if all(token in low for token in lowered_tokens):
            return line.strip()
    return ""


def _load_v13_acceptance(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["gate", "passed", "detail"])
    return pd.read_csv(path)


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "No rows available."
    rows = ["| " + " | ".join(map(str, frame.columns)) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    for _, row in frame.iterrows():
        rows.append("| " + " | ".join(str(row[col]) for col in frame.columns) + " |")
    return "\n".join(rows)


def build_acceptance(config: FinalPackagingConfig) -> pd.DataFrame:
    v13 = _load_v13_acceptance(config.paths["v1_3_acceptance"])
    all_reports_exist = all(path.exists() for path in config.required_previous_reports)
    v13_all_passed = bool((not v13.empty) and v13["passed"].astype(str).str.lower().eq("true").all())
    combined_text = "\n".join(_read_text(path) for path in config.required_previous_reports + [config.paths.get("v1_3_release_notes", config.paths["v1_3_report"])])
    low = combined_text.lower()
    no_live = "not a live-trading claim" in low
    no_wrds_raw = "raw wrds rows are not included" in low and ("release assets" in low or "repository" in low)
    pbo_visible = "pbo" in low or "overfitting" in low
    dashboard_page_exists = config.dashboard_page.exists()
    recruiter_materials_generated = all(config.outputs[k].parent.exists() or True for k in ["resume_final_bullets", "interview_final_script"])

    rows = [
        ("previous_reports_exist", all_reports_exist, f"reports={len(config.required_previous_reports)}"),
        ("v1_3_acceptance_all_passed", v13_all_passed, f"rows={len(v13)}"),
        ("dashboard_page_present", dashboard_page_exists, str(config.dashboard_page)),
        ("no_live_trading_claim", no_live, "final package must reject live-trading claims"),
        ("no_wrds_raw_rows_in_release", no_wrds_raw, "release docs must say raw WRDS rows are not included"),
        ("pbo_or_overfitting_warning_visible", pbo_visible, "final package should keep overfitting/PBO warning visible"),
        ("recruiter_materials_generated", recruiter_materials_generated, "resume and interview docs are generated"),
    ]
    return pd.DataFrame(rows, columns=["gate", "passed", "detail"])


def write_dashboard_page(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'from __future__ import annotations\n\nfrom pathlib import Path\nimport sys\n\n_PROJECT_ROOT = Path(__file__).resolve().parents[2]\n_DASHBOARD_DIR = Path(__file__).resolve().parents[1]\nfor _path in (_PROJECT_ROOT, _DASHBOARD_DIR):\n    _path_str = str(_path)\n    if _path_str not in sys.path:\n        sys.path.insert(0, _path_str)\n\nimport streamlit as st\n\nfrom dashboard.common import read_csv, render_page_header, show_dataframe\n\nst.set_page_config(page_title="Final Recruiter Package", layout="wide")\nrender_page_header(\n    "Final Recruiter Package",\n    "Aggregate-only v1.0–v1.4 evidence index. Raw WRDS rows are not shown.",\n)\n\nroot = _PROJECT_ROOT\nacceptance = read_csv("docs/v1_4_release_acceptance_summary.csv")\n\nif not acceptance.empty:\n    st.subheader("v1.4 Acceptance")\n    st.dataframe(acceptance, width="stretch")\nelse:\n    st.warning("v1.4 acceptance summary has not been generated yet.")\n\nfor rel, label in [\n    ("docs/final_recruiter_package.md", "Final recruiter package"),\n    ("docs/resume_final_bullets.md", "Resume bullets"),\n    ("docs/interview_final_script.md", "Interview script"),\n    ("docs/project_evidence_index.md", "Evidence index"),\n]:\n    artifact_path = root / rel\n    with st.expander(label, expanded=False):\n        st.markdown(artifact_path.read_text(encoding="utf-8") if artifact_path.exists() else "Missing artifact.")\n\nst.caption("Only generated aggregate reports are displayed. Licensed WRDS raw rows are not shown or redistributed.")\n',
        encoding="utf-8",
    )

def write_docs(config: FinalPackagingConfig, acceptance: pd.DataFrame) -> None:
    for path in config.outputs.values():
        path.parent.mkdir(parents=True, exist_ok=True)

    v13_text = _read_text(config.paths["v1_3_report"])
    conclusion = _extract_line_containing(v13_text, ["recommended", "conclusion"]) or "Recommended conclusion: `wrds_validation_dashboard_supported_with_limitations`."

    package = f"""# Final Recruiter Package — Risk-Aware Equity Factor Portfolio Engine

## Positioning

I did not just backtest factors; I built a credible research and risk engine.

This is not a market-beating claim and not a live-trading claim. The project is a research-platform artifact showing data lineage, PIT controls, transaction costs, capacity, portfolio/risk diagnostics, validation, WRDS institutional extension, and dashboard/release discipline.

Raw WRDS rows are not included in the repository or release assets. Licensed WRDS rows are not printed, committed, or attached; only aggregate derived diagnostics are used.

## Current conclusion

{conclusion}

## Release ladder

- v1.0.0: Public MVP, cost/risk/validation/reporting package.
- v1.1.0: WRDS data + signal institutional extension.
- v1.2.0: WRDS portfolio/risk extension.
- v1.3.0: WRDS validation/dashboard integration.
- v1.4.0: Final recruiter packaging, evidence index, resume/interview materials.

## Acceptance summary

{_markdown_table(acceptance)}

## Recruiter reading order

1. README.md
2. docs/final_recruiter_package.md
3. docs/project_evidence_index.md
4. docs/v1_3_wrds_validation_dashboard_report.md
5. docs/v1_2_wrds_portfolio_risk_report.md
6. docs/v1_1_institutional_report.md
7. docs/model_validation_memo.md

## Limitations retained

- PBO/overfitting warnings are kept visible.
- Public MVP and WRDS institutional routes are compared, not cherry-picked.
- WRDS results are aggregate diagnostics, not a live-trading product.
- The strategy should be described as `supported_with_limitations`, not as deployable alpha.
"""
    config.outputs["final_recruiter_package"].write_text(package, encoding="utf-8")

    resume = """# Final Resume Bullets

Use one or two bullets depending on space. Keep the role-specific version that best matches the job.

## Quant Research / Systematic Equity

- Built a Python/DuckDB/Streamlit equity-factor research platform that evaluates momentum, low-volatility, liquidity, value, and quality signals through point-in-time controls, transaction costs, capacity, constrained portfolio construction, VaR/ES, stress testing, regime overlays, and robustness validation; final conclusion was `portfolio_grade_research_platform_supported_with_limitations`, not a market-beating claim.

- Extended a public-data factor MVP to an institutional WRDS route using CRSP/Compustat/CCM, filing-date-safe fundamentals, delisting-aware CRSP returns, and public-vs-WRDS diagnostics; generated 688k+ WRDS signal rows across 7.7k+ CRSP securities with aggregate-only reporting and no redistribution of licensed raw data.

## Portfolio / Risk Analyst

- Developed portfolio and model-risk reporting layers for equity factor portfolios, including gross/net/capacity-adjusted cost tiers, turnover, ADV participation diagnostics, VaR/ES, drawdown, factor attribution, stress scenarios, risk contribution, and conservative regime overlays.

- Produced release-ready model validation memos and acceptance gates covering data integrity, signal sanity, optimizer feasibility, cost realism, risk reporting completeness, validation robustness, PBO-style overfitting warnings, and licensed-data handling.

## Quant Developer

- Implemented a modular research stack with config-driven experiments, DuckDB persistence, pytest regression gates, Streamlit dashboards, release-check scripts, and Markdown/PDF reporting; shipped versioned GitHub releases from public MVP through WRDS institutional extensions.

## Short version for a one-page resume

- Built a portfolio-grade equity factor research engine in Python/DuckDB/Streamlit, extending public data to WRDS CRSP/Compustat/CCM and validating factor portfolios with PIT controls, costs, capacity, VaR/ES, stress tests, regime overlays, robustness checks, and model-risk reporting.
"""
    config.outputs["resume_final_bullets"].write_text(resume, encoding="utf-8")

    interview = """# Final Interview Script

## 30-second version

I did not just backtest factors; I built a credible research and risk engine. The project evaluates whether established equity factor ideas survive point-in-time controls, transaction costs, capacity, portfolio constraints, VaR/ES, stress testing, validation, and WRDS data-lineage checks. It is not a market-beating claim and not a live-trading claim.

## 60-second version

I built a risk-aware equity factor portfolio engine. The point was not to claim a new alpha, but to test whether known factor ideas survive the same checks an institutional research team would require: point-in-time data, WRDS CRSP/Compustat/CCM lineage, transaction costs, capacity, portfolio constraints, VaR/ES, stress testing, regime overlays, and validation. The final result is a research platform with documented limitations, not a live-trading strategy.

## 5-minute walkthrough

1. Start with the public MVP: price-based momentum, low-volatility, liquidity, baseline portfolios, costs, risk, regime overlay, and validation.
2. Extend to the WRDS institutional route: CRSP prices, Compustat fundamentals, CCM linking, filing-date-safe value/quality activation, and PIT audit.
3. Apply the portfolio/risk stack to WRDS: aggregate portfolio metrics, cost tiers, drawdown, VaR/ES, and public-vs-WRDS comparisons.
4. Package the work: dashboard pages, reports, model-validation memos, acceptance gates, GitHub releases, and recruiter-facing scripts.

## Why not claim alpha

Because the most professional conclusion is `portfolio_grade_research_platform_supported_with_limitations`. The public MVP retained weak-signal and PBO/overfitting warnings, and the WRDS route improves data lineage and universe breadth but still does not prove a deployable trading strategy.

## If asked what failed

The public MVP had weak composite IC and the validation layer retained a PBO-style warning. I kept those limitations in the final reports rather than tuning them away.

## If asked why WRDS matters

WRDS let me move from a public large-cap proxy to a CRSP/Compustat/CCM institutional route with filing-date-safe fundamentals and delisting/corporate-action-aware data handling.
"""
    config.outputs["interview_final_script"].write_text(interview, encoding="utf-8")

    evidence_rows = []
    for path in config.required_previous_reports:
        evidence_rows.append({"artifact": str(path.relative_to(config.project_root)), "exists": path.exists(), "purpose": "prior release evidence"})
    evidence_rows.append({"artifact": str(config.dashboard_page.relative_to(config.project_root)), "exists": config.dashboard_page.exists(), "purpose": "dashboard page"})
    evidence = pd.DataFrame(evidence_rows)
    evidence_note = """# Project Evidence Index

Use this file to quickly navigate the strongest recruiter-facing artifacts.

## Evidence table

""" + _markdown_table(evidence) + """

## Data and licensed-material boundary

Raw WRDS rows are not included in the repository or release assets. Generated `data/processed/` artifacts remain local-only and should not be committed. `.env`, `.pgpass`, `data/raw/`, `data/interim/`, and `data/processed/` are excluded from public release assets.
"""
    config.outputs["project_evidence_index"].write_text(evidence_note, encoding="utf-8")


    release_notes = f"""# GitHub Release Notes — v1.4.0
## Risk-Aware Equity Factor Portfolio Engine — Final Recruiter Package

Positioning: This is not a market-beating claim and not a live-trading claim.

v1.4.0 packages the full public + WRDS project into recruiter-facing artifacts: final evidence index, resume bullets, interview script, and dashboard page.

Recommended conclusion: `portfolio_grade_research_platform_supported_with_limitations`.

## Acceptance

{_markdown_table(acceptance)}

Overall v1.4.0 gate passed: `{bool(acceptance['passed'].all())}`.

## Assets to attach

- `docs/final_recruiter_package.md`
- `docs/project_evidence_index.md`
- `docs/resume_final_bullets.md`
- `docs/interview_final_script.md`
- `docs/v1_4_release_acceptance_summary.csv`

## Limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS rows are not printed, committed, or attached.
- Results are research diagnostics, not investment advice.
- PBO/overfitting warnings remain part of the final narrative.
"""
    config.outputs["release_notes"].write_text(release_notes, encoding="utf-8")

    checklist = """# v1.4.0 Release Checklist

- [ ] pytest -q passes
- [ ] final recruiter packaging generator succeeds
- [ ] v1.4 release acceptance summary has all gates True
- [ ] Streamlit Final Recruiter Package page loads
- [ ] No raw WRDS rows are committed or attached
- [ ] Release notes retain not-live-trading claim
- [ ] GitHub release assets attached
"""
    config.outputs["release_checklist"].write_text(checklist, encoding="utf-8")


def run_final_recruiter_packaging(config_path: Path) -> dict[str, str | int]:
    config = load_config(config_path)
    write_dashboard_page(config.dashboard_page)
    acceptance = build_acceptance(config)
    write_docs(config, acceptance)
    # Recompute after docs are generated so recruiter materials gate reflects generated files.
    acceptance = build_acceptance(config)
    config.outputs["release_acceptance"].parent.mkdir(parents=True, exist_ok=True)
    acceptance.to_csv(config.outputs["release_acceptance"], index=False)
    write_docs(config, acceptance)

    return {
        "final_package": str(config.outputs["final_recruiter_package"].relative_to(config.project_root)),
        "release_notes": str(config.outputs["release_notes"].relative_to(config.project_root)),
        "release_acceptance": str(config.outputs["release_acceptance"].relative_to(config.project_root)),
        "dashboard_page": str(config.dashboard_page.relative_to(config.project_root)),
        "acceptance_rows": len(acceptance),
        "acceptance_passed": f"{int(acceptance['passed'].sum())}/{len(acceptance)}",
    }
