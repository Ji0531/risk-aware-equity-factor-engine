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

from dashboard.common import ROOT, read_csv, render_page_header, show_dataframe

render_page_header("Validation", "Robustness matrix, subperiods, purged CV, bootstrap uncertainty, PBO warning, and failure cases.")

acceptance = read_csv("data/processed/validation/validation_acceptance_summary.csv")
subperiod = read_csv("data/processed/validation/validation_subperiod_performance.csv")
cost = read_csv("data/processed/validation/validation_transaction_cost_sensitivity.csv")
purged = read_csv("data/processed/validation/validation_purged_cv_summary.csv")
bootstrap = read_csv("data/processed/validation/validation_bootstrap_summary.csv")
pbo = read_csv("data/processed/validation/validation_pbo_proxy.csv")

st.subheader("Validation acceptance")
show_dataframe(acceptance)

st.subheader("Transaction cost sensitivity")
show_dataframe(cost)

st.subheader("Purged CV")
show_dataframe(purged)

st.subheader("PBO proxy")
show_dataframe(pbo)

st.subheader("Bootstrap uncertainty")
show_dataframe(bootstrap, n=100)

st.subheader("Subperiod performance")
show_dataframe(subperiod, n=100)

memo_path = ROOT / "data/processed/validation/validation_failure_cases.md"
if memo_path.exists():
    st.subheader("Failure cases memo")
    st.markdown(memo_path.read_text(encoding="utf-8"))
else:
    st.warning("Missing validation failure memo.")
