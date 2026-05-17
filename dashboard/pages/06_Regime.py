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

render_page_header("Regime", "Rule-based stress states, exposure scaling, ablation, and momentum crash filter.")

states = read_csv("data/processed/regime/regime_state_summary.csv")
ablation = read_csv("data/processed/regime/regime_overlay_ablation.csv")
acceptance = read_csv("data/processed/regime/regime_acceptance_summary.csv")
momentum = read_csv("data/processed/regime/momentum_crash_filter_report.csv")
hmm = read_csv("data/processed/regime/hmm_diagnostic_report.csv")

st.subheader("Regime state summary")
show_dataframe(states)

st.subheader("Regime ablation")
show_dataframe(ablation)

st.subheader("Regime acceptance")
show_dataframe(acceptance)

st.subheader("Momentum crash filter")
show_dataframe(momentum)

st.subheader("HMM diagnostic")
show_dataframe(hmm)

st.info("Regime is a conservative risk overlay. Do not frame it as next-regime alpha prediction.")
