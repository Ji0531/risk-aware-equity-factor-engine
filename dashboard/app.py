from __future__ import annotations

from pathlib import Path
import sys

# Streamlit executes files from their script directory. When the entrypoint is
# dashboard/app.py, the repository root is not guaranteed to be on sys.path.
# Add it before importing dashboard.common so dashboard remains a package.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_DASHBOARD_DIR = Path(__file__).resolve().parent
for _path in (_PROJECT_ROOT, _DASHBOARD_DIR):
    _path_str = str(_path)
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

import streamlit as st

from dashboard.common import read_csv, metric_cards, render_page_header

st.set_page_config(page_title="Risk-Aware Equity Factor Engine", layout="wide")

render_page_header(
    "Risk-Aware Equity Factor Portfolio Engine",
    "From Alpha Signals to Cost-Aware Portfolio Risk Validation",
)

validation = read_csv("data/processed/validation/validation_acceptance_summary.csv")
risk = read_csv("data/processed/risk/risk_performance_summary.csv")
regime = read_csv("data/processed/regime/regime_overlay_ablation.csv")

if not validation.empty:
    passed = validation["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
    total = len(validation)
    conclusion = validation["recommended_conclusion"].dropna().iloc[0] if "recommended_conclusion" in validation.columns and validation["recommended_conclusion"].notna().any() else "NA"
    overall = validation["overall_validation_gate_passed"].astype(str).str.lower().isin(["true", "1", "yes"]).any() if "overall_validation_gate_passed" in validation.columns else False
    pbo = validation[validation["dimension"].astype(str).str.contains("pbo", case=False, na=False)]
    pbo_status = "warning" if not pbo.empty and not pbo["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).iloc[0] else "pass"
    metric_cards(
        [
            ("Validation dimensions passed", f"{passed}/{total}", None),
            ("Overall validation gate", str(overall), None),
            ("Conclusion", conclusion, None),
            ("PBO proxy status", pbo_status, "Warning is retained; this prevents overclaiming."),
        ]
    )
else:
    st.info("Run Week 9 validation and Week 10 packaging to populate dashboard summary cards.")

st.markdown(
    """
### What this dashboard is for

A recruiter should understand the project in 60 seconds from this Overview, and a quant/risk interviewer should find methodology depth in the subpages.

The project is **not** a live-trading claim. It is a research and risk engine that tests factor ideas through PIT controls, costs, capacity, optimization, risk attribution, regime ablation, and validation.
"""
)

if not risk.empty:
    st.subheader("Top risk/performance rows by Sharpe")
    cols = [c for c in ["strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "var_95", "es_95"] if c in risk.columns]
    st.dataframe(risk.sort_values("sharpe", ascending=False)[cols].head(10), use_container_width=True)

if not regime.empty:
    st.subheader("Regime overlay ablation preview")
    cols = [c for c in ["strategy", "cost_tier", "annualized_return_delta", "sharpe_delta", "max_drawdown_delta", "es_95_delta", "passed"] if c in regime.columns]
    st.dataframe(regime[cols].head(10), use_container_width=True)
