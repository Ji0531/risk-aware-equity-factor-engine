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

from dashboard.common import read_csv, render_page_header, show_dataframe

render_page_header("Portfolio", "Baseline portfolios, optimized portfolios, constraints, and holdings.")

baseline = read_csv("data/processed/backtests/baseline_metrics.csv")
optimized = read_csv("data/processed/optimized/optimized_metrics.csv")
optimizer_acceptance = read_csv("data/processed/optimized/optimizer_acceptance_summary.csv")
weights = read_csv("data/processed/optimized/optimized_portfolio_weights.csv")

st.subheader("Baseline metrics")
show_dataframe(baseline)

st.subheader("Optimized metrics")
show_dataframe(optimized)

st.subheader("Optimizer acceptance")
show_dataframe(optimizer_acceptance)

st.subheader("Latest optimized weights preview")
if not weights.empty and "rebalance_date" in weights.columns:
    latest = weights["rebalance_date"].max()
    show_dataframe(weights[weights["rebalance_date"] == latest].sort_values(["run_id", "target_weight"], ascending=[True, False]), n=200)
else:
    show_dataframe(weights)
