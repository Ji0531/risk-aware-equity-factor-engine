"""Week 10 final packaging report builder.

The builder reads local processed artifacts and creates recruiter-facing documents.
It deliberately preserves negative evidence and does not convert validation warnings into
claims of live tradability.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
import textwrap

import pandas as pd

from src.reporting.artifact_loader import artifact_catalog, load_artifacts, project_root_from, summarize_validation


@dataclass(frozen=True)
class PackagingResult:
    output_dir: Path
    files_written: list[Path]
    acceptance_summary: pd.DataFrame


def _fmt_float(x: object, digits: int = 4) -> str:
    try:
        if x is None or pd.isna(x):
            return "NA"
        return f"{float(x):.{digits}f}"
    except Exception:
        return str(x)


def _fmt_pct(x: object, digits: int = 2) -> str:
    try:
        if x is None or pd.isna(x):
            return "NA"
        return f"{100 * float(x):.{digits}f}%"
    except Exception:
        return str(x)


def _markdown_table(df: pd.DataFrame, columns: list[str] | None = None, n: int = 8) -> str:
    if df.empty:
        return "_No artifact available._\n"
    out = df.copy()
    if columns:
        keep = [c for c in columns if c in out.columns]
        if keep:
            out = out[keep]
    out = out.head(n)
    if out.empty:
        return "_No matching rows._\n"
    header = "| " + " | ".join(map(str, out.columns)) + " |"
    sep = "| " + " | ".join(["---"] * len(out.columns)) + " |"
    rows = []
    for _, row in out.iterrows():
        vals = []
        for val in row:
            if isinstance(val, float):
                vals.append(_fmt_float(val, 6))
            else:
                vals.append(str(val))
        rows.append("| " + " | ".join(vals) + " |")
    return "\n".join([header, sep, *rows]) + "\n"


def _section(title: str, body: str) -> str:
    return f"\n## {title}\n\n{body.strip()}\n"


def build_final_report_markdown(project_root: str | Path = ".") -> str:
    root = project_root_from(project_root)
    artifacts = load_artifacts(root)
    summary = summarize_validation(root)
    catalog = artifact_catalog(root)

    validation = artifacts["validation_acceptance"]
    risk_perf = artifacts["risk_performance"]
    cost_metrics = artifacts["cost_tier_metrics"]
    regime_ablation = artifacts["regime_ablation"]
    pbo = artifacts["validation_pbo"]
    pbo_value = summary.get("pbo_proxy")

    best_rows = pd.DataFrame()
    if not risk_perf.empty and "sharpe" in risk_perf.columns:
        best_rows = risk_perf.sort_values("sharpe", ascending=False)

    key_result = "No validation artifact was found."
    if summary["overall_passed"]:
        key_result = (
            f"The overall validation gate passed with conclusion `{summary['recommended_conclusion']}`. "
            f"{summary['passed_dimensions']} of {summary['total_dimensions']} dimensions passed. "
            "This supports a research-platform conclusion, not a live-trading claim."
        )

    pbo_note = "PBO proxy was not available."
    if pbo_value is not None:
        pbo_note = (
            f"The PBO-style proxy was `{_fmt_float(pbo_value, 4)}`. "
            "The pbo dimension failed, which warns that in-sample winner selection may not rank well out of sample."
        )

    text = f"""
# Risk-Aware Equity Factor Portfolio Engine

**From Alpha Signals to Cost-Aware Portfolio Risk Validation**

Prepared as a recruiting-ready research report. This document is generated from local processed artifacts and should be regenerated after any pipeline change.

## Executive Summary

This project is not a market-beating strategy claim. It is a small institutional-style research platform that tests whether established equity factor ideas remain credible after point-in-time data checks, transaction costs, capacity, constrained portfolio construction, risk attribution, VaR/ES, stress testing, conservative regime overlays, and validation diagnostics.

{key_result}

{pbo_note}

Recommended positioning:

```text
I did not just backtest factors; I built a credible research and risk engine.
```

## Pre-registered research questions

1. **Signal validity:** Do factor signals show positive IC or spread returns after winsorization, z-scoring, and sector-aware preprocessing?
2. **Implementation validity:** Do portfolios retain meaningful performance after costs, turnover, and capacity constraints?
3. **Risk validity:** Does risk-aware construction reduce drawdown, tail loss, and unintended exposures versus naive rank weighting?
4. **Regime overlay validity:** Does conservative exposure scaling improve downside risk without relying on aggressive factor timing?
5. **Robustness:** Are results stable across subperiods, cost assumptions, validation splits, and portfolio specifications?
"""

    text += _section(
        "Validation acceptance summary",
        _markdown_table(
            validation,
            [
                "dimension",
                "passed",
                "metric",
                "value",
                "overall_validation_gate_passed",
                "recommended_conclusion",
            ],
            n=12,
        ),
    )

    text += _section(
        "Headline performance and risk table",
        _markdown_table(
            best_rows,
            [
                "strategy",
                "cost_tier",
                "annualized_return",
                "annualized_volatility",
                "sharpe",
                "max_drawdown",
                "var_95",
                "es_95",
            ],
            n=12,
        ),
    )

    text += _section(
        "Transaction cost and capacity evidence",
        "The cost layer reports gross, linear-net, spread-net, impact-net, and capacity-adjusted tiers. "
        "These results are used as implementability diagnostics rather than post-hoc performance decoration.\n\n"
        + _markdown_table(
            cost_metrics,
            [
                "strategy",
                "cost_tier",
                "annualized_return",
                "annualized_volatility",
                "sharpe",
                "max_drawdown",
            ],
            n=15,
        ),
    )

    text += _section(
        "Regime overlay ablation",
        "The regime overlay is conservative: it scales exposure in prior-risk states and is not used as a next-regime alpha forecast. "
        "The correct interpretation is return sacrifice versus downside improvement.\n\n"
        + _markdown_table(
            regime_ablation,
            [
                "strategy",
                "cost_tier",
                "annualized_return_delta",
                "sharpe_delta",
                "max_drawdown_delta",
                "es_95_delta",
                "passed",
            ],
            n=15,
        ),
    )

    text += _section(
        "PBO-style overfitting warning",
        _markdown_table(pbo, ["metric", "n_splits", "n_candidates", "pbo_proxy", "median_oos_rank_pct", "mean_in_sample_metric", "mean_oos_metric"], n=5)
        + "\nA failed PBO-style proxy is intentionally retained. It prevents overclaiming and belongs in the failure-case appendix.",
    )

    text += _section(
        "Artifact completeness",
        _markdown_table(catalog, ["artifact", "path", "required", "exists", "size_bytes"], n=40),
    )

    text += _section(
        "Known limitations",
        """
- Public MVP universe uses current liquid large caps; survivorship and universe-selection limitations must be disclosed.
- Value and quality factors remain deferred until filing-date anchored fundamentals are integrated through WRDS/Compustat/CCM or conservative public filings.
- Cost and impact models are proxies, not broker execution records.
- Capacity estimates depend on simplified ADV and impact assumptions.
- Regime overlay is a downside-control experiment, not an alpha-timing engine.
- Validation passed overall, but the failed PBO proxy requires the conclusion to remain `research_supported_with_limitations`.
""",
    )

    text += _section(
        "Go/no-go decision",
        """
**Decision:** Research-supported with limitations.

The platform is suitable as a recruiting artifact and research engine. It is not suitable for live deployment without WRDS survivorship-free replication, filing-date anchored fundamentals, execution-data calibration, additional out-of-sample testing, and formal monitoring.
""",
    )

    return text.strip() + "\n"


def build_model_validation_memo_markdown(project_root: str | Path = ".") -> str:
    summary = summarize_validation(project_root)
    pbo_note = "PBO proxy not available."
    if summary.get("pbo_proxy") is not None:
        pbo_note = f"PBO proxy = {_fmt_float(summary['pbo_proxy'], 4)}; pbo dimension failed, so strategy-selection claims are downgraded."

    return f"""
# Model Validation Memo

## 1. Model purpose

The model supports cross-sectional equity ranking, risk-aware portfolio construction, and research backtesting. It is not live trading advice and is not approved for deployment.

## 2. Data assumptions

- Public route uses liquid U.S. large caps and must disclose survivorship risk.
- Prices and volume are ingested into a DuckDB research database.
- French factor benchmarks support factor attribution.
- Macro/regime features are release-date-aware where available and otherwise treated as diagnostics.
- Value and quality are deferred until PIT fundamentals are connected.

## 3. Methodology assumptions

- Signals are linear, transparent, and intentionally simple.
- Covariance estimates are sample/Ledoit-Wolf style approximations.
- Transaction costs use linear, spread-proxy, and square-root-impact approximations.
- Regime overlay uses prior risk states for exposure scaling, not alpha prediction.

## 4. Implementation controls

- Config-driven experiments.
- PIT audit tests.
- Unit tests for data, signals, costs, capacity, optimizer, VaR/ES, regime, validation, and packaging.
- Solver diagnostics and fallback path for constrained optimization.
- Generated reports read from artifacts, not from hardcoded headline numbers.

## 5. Validation results

Overall validation gate passed: `{summary.get('overall_passed')}`.
Recommended conclusion: `{summary.get('recommended_conclusion')}`.
Passed dimensions: `{summary.get('passed_dimensions')}` of `{summary.get('total_dimensions')}`.

{pbo_note}

## 6. Known limitations

- Public-only current-constituent universe limits institutional inference.
- No delisting-return adjustment in public MVP route.
- Spread and impact proxies are approximations.
- Borrow costs are not modeled for long-short portfolios.
- Initial-build ADV participation may require staged execution.
- 99% VaR exceptions and stress scenario calibration require monitoring.

## 7. Monitoring plan

Monitor IC decay, turnover spikes, capacity breaches, VaR exceptions, solver failures, exposure drift, factor attribution drift, and regime-state instability.

## 8. Go/no-go decision

```text
research_supported_with_limitations
```

Do not describe this as a deployable strategy until the WRDS-enhanced route and a more formal validation cycle are complete.
""".strip() + "\n"


def build_recruiter_readme_markdown(project_root: str | Path = ".") -> str:
    summary = summarize_validation(project_root)
    return f"""
# Recruiter README

## One-line summary

I built a risk-aware equity factor research engine that tests alpha ideas against point-in-time data controls, transaction costs, capacity, risk attribution, stress testing, regime overlays, and validation diagnostics.

## What to look at first

1. `README.md` for reproducible commands.
2. `dashboard/app.py` for the interactive overview.
3. `docs/final_report.md` for the research narrative.
4. `docs/model_validation_memo.md` for limitations and validation controls.
5. `data/processed/validation/validation_acceptance_summary.csv` for pass/fail discipline.

## Result framing

Recommended conclusion: `{summary.get('recommended_conclusion')}`.

This is not a market-beating claim. It is evidence that I can build, test, falsify, and document a systematic research stack.

## Best interview angle

The strongest part of the project is not a single Sharpe ratio. It is the engineering and research discipline: PIT checks, cost tiers, capacity, optimizer diagnostics, VaR/ES, factor attribution, regime ablation, purged CV, bootstrap uncertainty, and an explicit PBO warning.
""".strip() + "\n"


def build_resume_bullets_markdown(project_root: str | Path = ".") -> str:
    summary = summarize_validation(project_root)
    return f"""
# Resume Bullets

- Built a Python/DuckDB equity factor research engine covering data ingestion, point-in-time audits, signal diagnostics, portfolio construction, transaction costs, capacity, VaR/ES, stress tests, factor attribution, regime overlays, and validation.
- Implemented monthly factor signal diagnostics with IC/rank-IC, IC decay, quintile spreads, missingness, signal turnover, and explicit deferred PIT-fundamental components.
- Developed cost-aware baseline and constrained-MVO portfolios with solver diagnostics, turnover/sector/beta/ADV controls, fallback logic, and gross/net/capacity-adjusted reporting.
- Created risk and validation layers with historical VaR/ES, stress scenarios, FF5+MOM attribution, sector/security risk contribution, subperiod analysis, purged/embargoed CV, bootstrap confidence intervals, and PBO-style overfitting diagnostics.
- Packaged results into a Streamlit dashboard, final research report, model validation memo, and recruiter-facing documentation; final conclusion: `{summary.get('recommended_conclusion')}`.
""".strip() + "\n"


def build_interview_pitch_markdown(project_root: str | Path = ".") -> str:
    return """
# 60-Second Interview Pitch

I built a risk-aware equity factor research engine rather than a one-off factor backtest. The project starts with public price and benchmark factor data, loads it into DuckDB, runs PIT audits, computes transparent factor signals, and evaluates IC, rank IC, spread returns, and signal turnover.

Then it moves into portfolio construction: equal-weight and rank-weight baselines, cost and capacity layers, and constrained mean-variance optimization with solver and constraint diagnostics. Every result is split into gross, linear-net, spread-net, impact-net, and capacity-adjusted tiers.

The risk layer reports drawdown, VaR/ES, factor attribution, sector exposure, stress scenarios, and risk contribution. A conservative regime overlay scales exposure during stress states; it is not used as a factor-timing alpha model. Finally, validation covers subperiods, cost sensitivity, purged CV, bootstrap uncertainty, and a PBO-style warning.

The honest conclusion is that the platform is research-supported with limitations, not a live-trading strategy. The next institutional extension is WRDS/CRSP/Compustat replication with filing-date anchored fundamentals and survivorship-free universe construction.
""".strip() + "\n"


def build_reproducibility_checklist_markdown() -> str:
    return """
# Reproducibility Checklist

## Environment

- [ ] `conda activate risk-factor`
- [ ] `python --version` is Python 3.11+
- [ ] `pip install -r requirements.txt`
- [ ] `.env` exists locally and is not committed

## Data and artifacts

- [ ] DuckDB initialized with `sql/schema.sql`
- [ ] `prices_daily` populated
- [ ] `factor_benchmarks_daily` populated
- [ ] PIT audit passes
- [ ] Signal artifacts generated
- [ ] Baseline backtest artifacts generated
- [ ] Cost/capacity artifacts generated
- [ ] Optimized portfolio artifacts generated
- [ ] Risk report artifacts generated
- [ ] Regime overlay artifacts generated
- [ ] Validation artifacts generated

## Quality gates

- [ ] `pytest -q` passes
- [ ] Results include gross and net tiers
- [ ] Failure cases are documented
- [ ] Public-only limitations are explicit
- [ ] PBO warning is not hidden
- [ ] Dashboard opens with `streamlit run dashboard/app.py`
- [ ] Final report and model validation memo regenerate with `python -m src.reporting.run_packaging`
""".strip() + "\n"


def markdown_to_html(markdown_text: str, *, title: str = "Risk-Aware Equity Factor Report") -> str:
    lines = markdown_text.splitlines()
    body: list[str] = []
    in_pre = False
    for line in lines:
        if line.startswith("```"):
            body.append("<pre>" if not in_pre else "</pre>")
            in_pre = not in_pre
            continue
        if in_pre:
            body.append(escape(line))
        elif line.startswith("# "):
            body.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("### "):
            body.append(f"<h3>{escape(line[4:])}</h3>")
        elif line.startswith("- "):
            body.append(f"<p>&bull; {escape(line[2:])}</p>")
        elif line.strip().startswith("|"):
            body.append(f"<pre class='table'>{escape(line)}</pre>")
        elif not line.strip():
            body.append("<br>")
        else:
            body.append(f"<p>{escape(line)}</p>")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif; margin: 42px; line-height: 1.45; max-width: 1080px; }}
h1 {{ color: #152238; }}
h2 {{ margin-top: 32px; border-bottom: 1px solid #ddd; padding-bottom: 6px; }}
pre {{ background: #f7f7f9; padding: 12px; overflow-x: auto; border-radius: 6px; }}
pre.table {{ font-size: 12px; }}
</style>
</head>
<body>
{''.join(body)}
</body>
</html>
"""


def render_markdown_to_pdf(markdown_text: str, output_pdf: Path) -> bool:
    """Render a simple text-first PDF using matplotlib.

    This intentionally avoids extra dependencies. The generated PDF is a readable fallback;
    users may also print `final_report.html` to PDF for a more polished layout.

    Matplotlib PDFs can embed current timestamps by default, which makes
    `docs/final_report.pdf` appear modified after every packaging run. Stable
    metadata keeps the release artifact reproducible enough for Git status checks.
    """
    try:
        from datetime import datetime, timezone

        from matplotlib.backends.backend_pdf import PdfPages
        import matplotlib.pyplot as plt
    except Exception:
        return False

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    wrapped_lines: list[str] = []
    for raw in markdown_text.splitlines():
        if not raw:
            wrapped_lines.append("")
        else:
            wrapped_lines.extend(textwrap.wrap(raw, width=92, replace_whitespace=False) or [""])
    lines_per_page = 46
    stable_metadata = {
        "Title": "Risk-Aware Equity Factor Portfolio Engine",
        "Author": "risk-aware-equity-factor-engine",
        "Subject": "Generated research report",
        "Creator": "src.reporting.report_builder",
        "Producer": "matplotlib",
        "CreationDate": datetime(2000, 1, 1, tzinfo=timezone.utc),
        "ModDate": datetime(2000, 1, 1, tzinfo=timezone.utc),
    }
    with PdfPages(output_pdf, metadata=stable_metadata) as pdf:
        for start in range(0, len(wrapped_lines), lines_per_page):
            fig = plt.figure(figsize=(8.5, 11))
            fig.text(
                0.06,
                0.96,
                "\n".join(wrapped_lines[start : start + lines_per_page]),
                va="top",
                ha="left",
                family="monospace",
                fontsize=8.5,
            )
            fig.text(0.5, 0.025, f"Page {start // lines_per_page + 1}", ha="center", fontsize=8)
            pdf.savefig(fig)
            plt.close(fig)
    return True


def build_packaging_bundle(
    project_root: str | Path = ".",
    output_dir: str | Path = "docs",
    *,
    include_pdf: bool = False,
) -> PackagingResult:
    root = project_root_from(project_root)
    out = (root / output_dir).resolve() if not Path(output_dir).is_absolute() else Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    final_md = build_final_report_markdown(root)
    validation_md = build_model_validation_memo_markdown(root)
    recruiter_md = build_recruiter_readme_markdown(root)
    resume_md = build_resume_bullets_markdown(root)
    pitch_md = build_interview_pitch_markdown(root)
    checklist_md = build_reproducibility_checklist_markdown()

    files: list[Path] = []
    for filename, content in [
        ("final_report.md", final_md),
        ("model_validation_memo.md", validation_md),
        ("recruiter_readme.md", recruiter_md),
        ("resume_bullets.md", resume_md),
        ("interview_pitch.md", pitch_md),
        ("reproducibility_checklist.md", checklist_md),
    ]:
        path = out / filename
        path.write_text(content, encoding="utf-8")
        files.append(path)

    html_path = out / "final_report.html"
    html_path.write_text(markdown_to_html(final_md), encoding="utf-8")
    files.append(html_path)

    pdf_path = out / "final_report.pdf"
    pdf_created = False
    if include_pdf:
        pdf_created = render_markdown_to_pdf(final_md, pdf_path)
        if pdf_created:
            files.append(pdf_path)

    summary = summarize_validation(root)
    acceptance = pd.DataFrame(
        [
            {"gate": "final_report_md", "passed": (out / "final_report.md").exists(), "detail": "Markdown report generated"},
            {"gate": "final_report_html", "passed": html_path.exists(), "detail": "Printable HTML report generated"},
            {"gate": "final_report_pdf", "passed": (not include_pdf) or pdf_created, "detail": "PDF generated when include_pdf=True"},
            {"gate": "model_validation_memo", "passed": (out / "model_validation_memo.md").exists(), "detail": "Model validation memo generated"},
            {"gate": "recruiter_materials", "passed": all((out / f).exists() for f in ["recruiter_readme.md", "resume_bullets.md", "interview_pitch.md"]), "detail": "Recruiter materials generated"},
            {"gate": "validation_gate", "passed": bool(summary.get("overall_passed")), "detail": str(summary.get("recommended_conclusion"))},
            {"gate": "pbo_warning_documented", "passed": summary.get("pbo_proxy") is not None, "detail": f"pbo_proxy={summary.get('pbo_proxy')}"},
        ]
    )
    acceptance_path = out / "packaging_acceptance_summary.csv"
    acceptance.to_csv(acceptance_path, index=False)
    files.append(acceptance_path)
    return PackagingResult(output_dir=out, files_written=files, acceptance_summary=acceptance)
