from __future__ import annotations

from pathlib import Path
import sys

# Streamlit pages are executed as standalone scripts. Add the repository root
# before importing dashboard.common so multipage imports work from any page.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DASHBOARD_DIR = Path(__file__).resolve().parents[1]
for _path in (_PROJECT_ROOT, _DASHBOARD_DIR):
    _path_str = str(_path)
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

import streamlit as st

from dashboard.common import read_csv, render_page_header, show_dataframe, metric_cards

render_page_header("Overview", "Validation gate, headline metrics, and project interpretation.")

validation = read_csv("data/processed/validation/validation_acceptance_summary.csv")
risk = read_csv("data/processed/risk/risk_performance_summary.csv")
subperiod = read_csv("data/processed/validation/validation_subperiod_performance.csv")

if not validation.empty:
    passed = validation["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
    total = len(validation)
    conclusion = validation["recommended_conclusion"].dropna().iloc[0] if "recommended_conclusion" in validation.columns and validation["recommended_conclusion"].notna().any() else "NA"
    metric_cards([
        ("Validation passed", f"{passed}/{total}", None),
        ("Conclusion", conclusion, None),
        ("Research claim", "limited", "Do not frame as live trading."),
    ])
    st.subheader("Validation acceptance summary")
    show_dataframe(validation)
else:
    st.warning("Validation summary missing. Run Week 9 and Week 10 packaging first.")

if not risk.empty:
    st.subheader("Headline performance by Sharpe")
    cols = [c for c in ["strategy", "cost_tier", "annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "var_95", "es_95"] if c in risk.columns]
    show_dataframe(risk.sort_values("sharpe", ascending=False)[cols], n=20)

if not subperiod.empty:
    st.subheader("Full-sample and subperiod preview")
    cols = [c for c in ["subperiod", "strategy", "cost_tier", "variant", "annualized_return", "sharpe", "max_drawdown", "positive_sharpe"] if c in subperiod.columns]
    show_dataframe(subperiod[cols], n=80)
