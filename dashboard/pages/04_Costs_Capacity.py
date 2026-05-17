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

render_page_header("Costs / Capacity", "Cost tiers, cost drag, turnover, capacity curve, and ADV usage.")

metrics = read_csv("data/processed/costs_capacity/baseline_metrics_cost_tiers.csv")
cost_drag = read_csv("data/processed/costs_capacity/cost_drag_by_source.csv")
adv = read_csv("data/processed/costs_capacity/adv_usage.csv")
capacity = read_csv("data/processed/costs_capacity/capacity_summary.csv")
curve = read_csv("data/processed/costs_capacity/capacity_curve.csv")
turnover = read_csv("data/processed/costs_capacity/turnover_decomposition.csv")

st.subheader("Cost-tier metrics")
show_dataframe(metrics)

st.subheader("Cost drag by source")
show_dataframe(cost_drag)

st.subheader("ADV usage")
show_dataframe(adv)

st.subheader("Capacity summary")
show_dataframe(capacity)

st.subheader("Capacity curve")
show_dataframe(curve, n=100)

st.subheader("Turnover decomposition")
show_dataframe(turnover)
