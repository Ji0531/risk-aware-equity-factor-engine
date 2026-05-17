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

render_page_header("Signals", "IC, rank IC, IC decay, quintile spreads, missingness, and turnover.")

ic = read_csv("data/processed/signals/signal_ic_summary.csv")
spreads = read_csv("data/processed/signals/quintile_spreads.csv")
missing = read_csv("data/processed/signals/signal_missingness.csv")
turnover = read_csv("data/processed/signals/signal_turnover.csv")
correlations = read_csv("data/processed/signals/signal_correlations.csv")

st.subheader("IC summary")
show_dataframe(ic)

st.subheader("Signal turnover")
show_dataframe(turnover)

st.subheader("Signal correlations")
show_dataframe(correlations)

st.subheader("Quintile spreads")
show_dataframe(spreads, n=100)

st.subheader("Missingness")
show_dataframe(missing, n=100)

st.info("Value and quality should remain deferred until filing-date anchored fundamentals are available. Do not fake them from non-PIT data.")
