from __future__ import annotations

from pathlib import Path
import sys
from typing import Iterable

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="Risk-Aware Equity Factor Engine",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------------------------------------------------
# Paths and helpers
# -----------------------------------------------------------------------------

PATHS = {
    "decision": (
        "data/processed/experiments/final_decision_matrix.csv",
        "demo_outputs/final_decision_matrix.csv",
    ),
    "registry_status": (
        "data/processed/experiments/final_registry_status.csv",
        "demo_outputs/final_registry_status.csv",
    ),
    "full_composite": (
        "data/processed/experiments/final_full_period_composite_comparison.csv",
        "demo_outputs/final_full_period_composite_comparison.csv",
    ),
    "full_quality": (
        "data/processed/experiments/final_full_period_quality_comparison.csv",
        "demo_outputs/final_full_period_quality_comparison.csv",
    ),
    "subperiod_best": (
        "data/processed/experiments/final_subperiod_best.csv",
        "demo_outputs/final_subperiod_best.csv",
    ),
    "subperiod_composite": (
        "data/processed/experiments/final_subperiod_composite_comparison.csv",
        "demo_outputs/final_subperiod_composite_comparison.csv",
    ),
    "subperiod_quality": (
        "data/processed/experiments/final_subperiod_quality_comparison.csv",
        "demo_outputs/final_subperiod_quality_comparison.csv",
    ),
    "top_sharpe": (
        "data/processed/experiments/final_top_by_sharpe.csv",
        "demo_outputs/final_top_by_sharpe.csv",
    ),
    "top_return": (
        "data/processed/experiments/final_top_by_return.csv",
        "demo_outputs/final_top_by_return.csv",
    ),
    "portfolio_metrics": (
        "data/processed/wrds_portfolio_risk/wrds_portfolio_metrics.csv",
        "demo_outputs/wrds_portfolio_metrics.csv",
    ),
    "acceptance": (
        "data/processed/wrds_portfolio_risk/wrds_portfolio_acceptance_summary.csv",
        "demo_outputs/wrds_portfolio_acceptance_summary.csv",
    ),
    "synthesis_md": (
        "docs/final_wrds_experiment_synthesis.md",
        "demo_outputs/final_wrds_experiment_synthesis.md",
    ),
}

IMAGE_PATHS = {
    "wealth": (
        "data/processed/wrds_portfolio_risk/plots/cumulative_wealth_gross.png",
        "demo_outputs/plots/wrds/cumulative_wealth_gross.png",
    ),
    "drawdown": (
        "data/processed/wrds_portfolio_risk/plots/drawdown_gross.png",
        "demo_outputs/plots/wrds/drawdown_gross.png",
    ),
    "cost_sharpe": (
        "data/processed/wrds_portfolio_risk/plots/cost_tier_sharpe.png",
        "demo_outputs/plots/wrds/cost_tier_sharpe.png",
    ),
    "tail_risk": (
        "data/processed/wrds_portfolio_risk/plots/var_es_comparison.png",
        "demo_outputs/plots/wrds/var_es_comparison.png",
    ),
    "signal_ic": (
        "data/processed/wrds_portfolio_risk/plots/ic_rank_heatmap.png",
        "demo_outputs/plots/wrds/ic_rank_heatmap.png",
    ),
}


@st.cache_data(show_spinner=False)
def _read_csv_from_tuple(paths: tuple[str, ...]) -> pd.DataFrame:
    path = _first_existing(paths)
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path)


def _first_existing(paths: Iterable[str | Path]) -> Path | None:
    for raw in paths:
        p = ROOT / raw
        if p.exists() and p.stat().st_size > 0:
            return p
    return None


def read_csv(name: str) -> pd.DataFrame:
    return _read_csv_from_tuple(PATHS[name])


def read_text(name: str) -> str:
    path = _first_existing(PATHS[name])
    return path.read_text(encoding="utf-8") if path else ""


def image_path(name: str) -> Path | None:
    return _first_existing(IMAGE_PATHS[name])


def source_mode() -> str:
    decision_path = _first_existing(PATHS["decision"])
    if decision_path and str(decision_path.relative_to(ROOT)).startswith("demo_outputs"):
        return "Demo aggregates"
    if decision_path:
        return "Local WRDS run"
    return "No result files found"


def pct(x: object, digits: int = 1) -> str:
    try:
        return f"{float(x) * 100:.{digits}f}%"
    except Exception:
        return "—"


def num(x: object, digits: int = 3) -> str:
    try:
        return f"{float(x):.{digits}f}"
    except Exception:
        return "—"


def nice_strategy(value: object) -> str:
    mapping = {
        "wrds_equal_weight": "Equal weight",
        "wrds_rank_composite_long_only": "Composite",
        "wrds_rank_lowvol_long_only": "Low-vol",
        "wrds_rank_momentum_long_only": "Momentum",
        "wrds_rank_quality_long_only": "Quality / profitability",
        "wrds_rank_value_long_only": "Value",
        "wrds_rank_liquidity_long_only": "Liquidity",
    }
    text = str(value)
    return mapping.get(text, text.replace("wrds_rank_", "").replace("_long_only", "").replace("_", " ").title())


def style_metrics(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    if "strategy" in out.columns:
        out["strategy"] = out["strategy"].map(nice_strategy)
    for col in ["annualized_return", "annualized_volatility", "max_drawdown", "var_95", "es_95", "var_99", "es_99"]:
        if col in out.columns:
            out[col] = out[col].map(lambda x: pct(x, 2))
    for col in ["sharpe", "ending_wealth"]:
        if col in out.columns:
            out[col] = out[col].map(lambda x: num(x, 3))
    return out


def card(label: str, value: str, caption: str | None = None) -> None:
    st.markdown(f"<div class='metric-card'><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div>" + (f"<div class='metric-caption'>{caption}</div>" if caption else "") + "</div>", unsafe_allow_html=True)


def section_title(title: str, subtitle: str | None = None) -> None:
    st.markdown(f"### {title}")
    if subtitle:
        st.caption(subtitle)


def display_table(df: pd.DataFrame, cols: list[str] | None = None, height: int | None = None) -> None:
    if df.empty:
        st.info("No rows found. Run the pipeline or use the bundled demo outputs.")
        return
    view = df[cols].copy() if cols else df.copy()
    st.dataframe(style_metrics(view), use_container_width=True, height=height)


def composite_chart(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Composite comparison is not available yet.")
        return
    chart = df.copy()
    chart["label"] = chart["experiment"].str.replace("_", " ").str.title()
    fig = px.bar(
        chart.sort_values("sharpe", ascending=True),
        x="sharpe",
        y="label",
        orientation="h",
        text=chart.sort_values("sharpe", ascending=True)["sharpe"].map(lambda x: f"{x:.3f}"),
        labels={"sharpe": "Sharpe", "label": ""},
        title=None,
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(height=340, margin=dict(l=8, r=40, t=10, b=10), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


def return_vol_scatter(df: pd.DataFrame) -> None:
    if df.empty:
        return
    chart = df.copy()
    if "strategy" in chart.columns:
        chart["strategy_label"] = chart["strategy"].map(nice_strategy)
    else:
        chart["strategy_label"] = chart.get("experiment", "row")
    fig = px.scatter(
        chart,
        x="annualized_volatility",
        y="annualized_return",
        size="ending_wealth" if "ending_wealth" in chart.columns else None,
        color="strategy_label",
        hover_data=[c for c in ["sharpe", "max_drawdown", "ending_wealth"] if c in chart.columns],
        labels={
            "annualized_volatility": "Annualized volatility",
            "annualized_return": "Annualized return",
            "strategy_label": "Strategy",
        },
    )
    fig.update_layout(height=360, margin=dict(l=8, r=8, t=10, b=10))
    fig.update_xaxes(tickformat=".0%")
    fig.update_yaxes(tickformat=".0%")
    st.plotly_chart(fig, use_container_width=True)


def line_by_period(df: pd.DataFrame, title: str) -> None:
    if df.empty or not {"period", "variant", "sharpe"}.issubset(df.columns):
        st.info("Subperiod table is not available yet.")
        return
    chart = df.copy()
    chart["variant"] = chart["variant"].str.replace("_", " ").str.title()
    fig = px.line(chart, x="period", y="sharpe", color="variant", markers=True, title=title)
    fig.update_layout(height=360, margin=dict(l=8, r=8, t=20, b=10), legend_title_text="Variant")
    st.plotly_chart(fig, use_container_width=True)


def image_or_message(name: str, caption: str) -> None:
    path = image_path(name)
    if path:
        st.image(str(path), caption=caption, use_container_width=True)
    else:
        st.info(f"{caption} is generated after running `python -m src.reporting.run_wrds_visual_report`.")


# -----------------------------------------------------------------------------
# Styling
# -----------------------------------------------------------------------------

st.markdown(
    """
<style>
.block-container { padding-top: 2.1rem; padding-bottom: 3rem; max-width: 1240px; }
h1 { letter-spacing: -0.03em; }
h2, h3 { letter-spacing: -0.02em; }
.metric-card {
    border: 1px solid #e6eaf0;
    border-radius: 18px;
    padding: 18px 18px 16px 18px;
    background: linear-gradient(180deg, #ffffff 0%, #fafbfc 100%);
    min-height: 116px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.metric-label { color: #667085; font-size: 0.86rem; margin-bottom: 7px; }
.metric-value { color: #101828; font-size: 1.65rem; font-weight: 700; line-height: 1.12; }
.metric-caption { color: #667085; font-size: 0.84rem; margin-top: 8px; }
.callout {
    border-left: 4px solid #2f80ed;
    background: #f5f9ff;
    padding: 14px 16px;
    border-radius: 12px;
    color: #344054;
}
.soft-box {
    border: 1px solid #e6eaf0;
    border-radius: 16px;
    padding: 16px;
    background: #fff;
}
.small-note { color: #667085; font-size: 0.86rem; }
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Pages
# -----------------------------------------------------------------------------

def overview_page() -> None:
    decision = read_csv("decision")
    composite = read_csv("full_composite")
    quality = read_csv("full_quality")
    status = read_csv("registry_status")
    top_sharpe = read_csv("top_sharpe")

    st.title("Risk-Aware Equity Factor Engine")
    st.markdown(
        "A Python research system for testing equity factor ideas with point-in-time fundamentals, "
        "portfolio construction, cost tiers, and risk diagnostics."
    )

    mode = source_mode()
    st.caption(f"Source: {mode}. Add `data/processed/` to replace bundled demo aggregates with your latest WRDS run.")

    rows = int(status["registry_rows"].iloc[0]) if not status.empty and "registry_rows" in status.columns else 635
    experiments = int(status["experiments"].iloc[0]) if not status.empty and "experiments" in status.columns else 21
    acceptance = str(status["acceptance_passed"].iloc[0]) if not status.empty and "acceptance_passed" in status.columns else "8/8"

    best_composite = "lowvol_value"
    best_quality = "profitability_only"
    best_single = "Low-vol"
    if not decision.empty:
        for _, row in decision.iterrows():
            cat = str(row.get("category", "")).lower()
            if "single-factor" in cat:
                best_single = str(row.get("winner_or_status", best_single)).replace("wrds_rank_", "").replace("_long_only", "").replace("_", " ").title()
            if "composite by sharpe" in cat:
                best_composite = str(row.get("winner_or_status", best_composite))
            if "quality replacement" in cat:
                best_quality = str(row.get("winner_or_status", best_quality))

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        card("Experiments", f"{experiments}", f"{rows:,} aggregate metric rows")
    with c2:
        card("Validation", acceptance, "portfolio/risk gates")
    with c3:
        card("Best single factor", best_single, "full-period Sharpe")
    with c4:
        card("Best composite", best_composite, "full-period Sharpe")

    st.markdown("<br/>", unsafe_allow_html=True)
    left, right = st.columns([1.05, 1])
    with left:
        section_title("Main takeaways")
        st.markdown(
            """
<div class='callout'>
<b>Low-volatility</b> is the strongest full-period single factor by Sharpe. <b>Value</b> produces the highest ending wealth, but with larger drawdowns. The original quality sleeve was rebuilt after a component audit; <b>profitability-only</b> is the strongest replacement.
</div>
""",
            unsafe_allow_html=True,
        )
        st.markdown(
            """
- **WRDS route:** CRSP + Compustat + CCM, with point-in-time fundamentals.
- **Portfolio layer:** long-only rank portfolios, cost tiers, turnover, capacity, VaR/ES, and drawdown.
- **Experiment layer:** compares base, no-quality, low-vol/value, profitability, subperiod, and cost-stress variants.
"""
        )
    with right:
        section_title("Full-period composite ranking")
        composite_chart(composite)

    st.divider()
    section_title("Project map")
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown("**1. Build signals**  \\nMomentum, low-vol, liquidity, value, and quality/profitability signals.")
    with p2:
        st.markdown("**2. Test portfolios**  \\nRank-based portfolios with gross, net, spread, impact, and capacity-adjusted results.")
    with p3:
        st.markdown("**3. Compare experiments**  \\n21 factor variants summarized into a decision table and subperiod views.")

    st.divider()
    section_title("Quick result tables")
    t1, t2 = st.tabs(["Decision table", "Top rows by Sharpe"])
    with t1:
        display_table(decision, height=250)
    with t2:
        display_table(top_sharpe, height=260)

    with st.expander("Data note"):
        st.markdown(
            "This repository ships with aggregate demo outputs. The full local WRDS run uses licensed data and should stay outside GitHub. The dashboard automatically prefers `data/processed/` when those files exist."
        )


def experiments_page() -> None:
    decision = read_csv("decision")
    composite = read_csv("full_composite")
    quality = read_csv("full_quality")
    sub_best = read_csv("subperiod_best")
    sub_comp = read_csv("subperiod_composite")
    sub_quality = read_csv("subperiod_quality")

    st.title("Experiment Results")
    st.markdown("The final comparison across factor variants, quality definitions, and market subperiods.")

    c1, c2 = st.columns([1.1, 1])
    with c1:
        section_title("Decision table")
        display_table(decision, height=310)
    with c2:
        section_title("Composite Sharpe")
        composite_chart(composite)

    st.divider()
    col_a, col_b = st.columns(2)
    with col_a:
        section_title("Quality / profitability replacements")
        display_table(
            quality,
            ["experiment", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth", "acceptance_passed"],
            height=250,
        )
        if not quality.empty:
            q = quality.copy()
            q["label"] = q["experiment"].str.replace("_", " ").str.title()
            fig = px.bar(q.sort_values("sharpe"), x="sharpe", y="label", orientation="h", text="sharpe")
            fig.update_traces(texttemplate="%{text:.3f}", textposition="outside", cliponaxis=False)
            fig.update_layout(height=280, margin=dict(l=8, r=30, t=5, b=5), yaxis_title="", xaxis_title="Sharpe")
            st.plotly_chart(fig, use_container_width=True)
    with col_b:
        section_title("Best strategy by subperiod")
        display_table(
            sub_best,
            ["experiment", "strategy", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth"],
            height=250,
        )
        st.markdown(
            "**Readout:** lowvol_value leads 2010–2019 composite Sharpe; profitability_only leads the 2020–2024 composite comparison."
        )

    st.divider()
    a, b = st.columns(2)
    with a:
        section_title("Composite variants by period")
        line_by_period(sub_comp, "")
    with b:
        section_title("Quality variants by period")
        line_by_period(sub_quality, "")

    with st.expander("Raw aggregate tables"):
        st.markdown("**Subperiod composite comparison**")
        display_table(sub_comp, height=260)
        st.markdown("**Subperiod quality comparison**")
        display_table(sub_quality, height=260)


def portfolio_page() -> None:
    metrics = read_csv("portfolio_metrics")
    acceptance = read_csv("acceptance")
    top_return = read_csv("top_return")

    st.title("Portfolio & Risk Diagnostics")
    st.markdown("Portfolio-level performance, drawdown, cost sensitivity, and risk checks.")

    if metrics.empty:
        st.info("Portfolio metrics are not available yet.")
        return

    gross = metrics[metrics.get("cost_tier", "gross").astype(str).eq("gross")].copy()
    if gross.empty:
        gross = metrics.copy()

    best = gross.sort_values("sharpe", ascending=False).iloc[0]
    ret = gross.sort_values("annualized_return", ascending=False).iloc[0]
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        card("Best Sharpe", nice_strategy(best["strategy"]), f"Sharpe {float(best['sharpe']):.3f}")
    with d2:
        card("Highest return", nice_strategy(ret["strategy"]), pct(ret["annualized_return"], 2))
    with d3:
        card("Best drawdown", pct(gross["max_drawdown"].max(), 2), "least severe max drawdown")
    with d4:
        card("Acceptance", str(acceptance["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()) + "/" + str(len(acceptance)) if not acceptance.empty else "—", "aggregate gates")

    st.divider()
    tabs = st.tabs(["Performance", "Risk", "Cost", "Acceptance"])
    with tabs[0]:
        left, right = st.columns([1.1, 1])
        with left:
            image_or_message("wealth", "Cumulative wealth")
        with right:
            section_title("Return vs volatility")
            return_vol_scatter(gross)
            section_title("Gross metrics")
            display_table(gross, ["strategy", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth"], height=260)
    with tabs[1]:
        left, right = st.columns([1.1, 1])
        with left:
            image_or_message("drawdown", "Drawdown")
        with right:
            image_or_message("tail_risk", "VaR / ES comparison")
    with tabs[2]:
        image_or_message("cost_sharpe", "Cost-tier Sharpe sensitivity")
        section_title("Top rows by annualized return")
        display_table(top_return, height=240)
    with tabs[3]:
        display_table(acceptance, height=300)


def methodology_page() -> None:
    synthesis = read_text("synthesis_md")

    st.title("Methodology & Runbook")
    st.markdown("How the project is structured and how to reproduce the main outputs.")

    section_title("Pipeline")
    st.markdown(
        """
1. **Data route:** public-data MVP, plus an institutional WRDS route using CRSP, Compustat, and CCM.
2. **Signal layer:** momentum, low-volatility, liquidity, value, and quality/profitability factors.
3. **Portfolio layer:** rank-based long-only portfolios with gross, linear, spread, impact, and capacity-adjusted cost tiers.
4. **Risk layer:** Sharpe, drawdown, ending wealth, VaR/ES, turnover, cost drag, and acceptance gates.
5. **Experiment layer:** 21 aggregate experiment variants summarized in `final_decision_matrix.csv`.
"""
    )

    section_title("Run locally")
    st.code(
        """conda create -n risk-factor python=3.12 -y
conda activate risk-factor
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run dashboard/app.py""",
        language="bash",
    )

    section_title("Run with WRDS")
    st.code(
        """pip install -r requirements-wrds.txt
export WRDS_USERNAME=<your_wrds_username>
python -m src.data.run_wrds_institutional_pipeline --config configs/wrds.yaml --username "$WRDS_USERNAME" --create-pgpass
python -m src.data.wrds_access_probe --username "$WRDS_USERNAME"
python -m src.data.run_wrds_institutional_pipeline --config configs/wrds.yaml --username "$WRDS_USERNAME"
python -m src.signals.run_wrds_value_quality_signals --db data/processed/research.duckdb --config configs/wrds_signals.yaml --output-dir data/processed/signals_wrds_full
python -m src.backtest.run_wrds_portfolio_risk --config configs/wrds_portfolio_risk.yaml""",
        language="bash",
    )

    section_title("Repository hygiene")
    st.markdown(
        """
- Keep `data/`, DuckDB files, `.env`, and `.pgpass` out of GitHub.
- The bundled demo outputs are aggregate CSV/PNG/MD files only.
- Add your own `data/processed/` folder locally to switch the dashboard from demo mode to your latest run.
"""
    )

    if synthesis:
        with st.expander("Final synthesis markdown"):
            st.markdown(synthesis)


# -----------------------------------------------------------------------------
# Router
# -----------------------------------------------------------------------------

pages = {
    "Dashboard": [
        st.Page(overview_page, title="Overview", icon="📌"),
        st.Page(experiments_page, title="Experiment Results", icon="🧪"),
        st.Page(portfolio_page, title="Portfolio & Risk", icon="📊"),
        st.Page(methodology_page, title="Methodology", icon="🛠️"),
    ]
}

with st.sidebar:
    st.markdown("### Risk-Aware Factor Engine")
    st.caption("Equity factors · WRDS route · portfolio risk")
    st.divider()

pg = st.navigation(pages, position="sidebar", expanded=True)
pg.run()
