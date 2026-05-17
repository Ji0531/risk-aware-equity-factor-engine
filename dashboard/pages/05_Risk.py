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

render_page_header("Risk", "Drawdown, VaR/ES, exceptions, factor attribution, stress losses, and risk contribution.")

risk_perf = read_csv("data/processed/risk/risk_performance_summary.csv")
tail = read_csv("data/processed/risk/tail_risk_summary.csv")
exceptions = read_csv("data/processed/risk/var_exception_summary.csv")
attribution = read_csv("data/processed/risk/factor_attribution_full_sample.csv")
stress = read_csv("data/processed/risk/stress_scenario_losses.csv")
sector_rc = read_csv("data/processed/risk/sector_risk_contribution_latest.csv")
security_rc = read_csv("data/processed/risk/security_risk_contribution_latest.csv")

st.subheader("Risk performance")
show_dataframe(risk_perf)

st.subheader("Tail risk")
show_dataframe(tail)

st.subheader("VaR exceptions")
show_dataframe(exceptions)

st.subheader("FF5 + momentum attribution")
show_dataframe(attribution)

st.subheader("Stress scenario losses")
show_dataframe(stress)

st.subheader("Latest sector risk contribution")
show_dataframe(sector_rc)

st.subheader("Latest security risk contribution")
show_dataframe(security_rc, n=50)
