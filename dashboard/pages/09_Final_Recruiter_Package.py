from __future__ import annotations

from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DASHBOARD_DIR = Path(__file__).resolve().parents[1]
for _path in (_PROJECT_ROOT, _DASHBOARD_DIR):
    _path_str = str(_path)
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

import streamlit as st

from dashboard.common import read_csv, render_page_header, show_dataframe

st.set_page_config(page_title="Final Recruiter Package", layout="wide")
render_page_header(
    "Final Recruiter Package",
    "Aggregate-only v1.0–v1.4 evidence index. Raw WRDS rows are not shown.",
)

root = _PROJECT_ROOT
acceptance = read_csv("docs/v1_4_release_acceptance_summary.csv")

if not acceptance.empty:
    st.subheader("v1.4 Acceptance")
    st.dataframe(acceptance, width="stretch")
else:
    st.warning("v1.4 acceptance summary has not been generated yet.")

for rel, label in [
    ("docs/final_recruiter_package.md", "Final recruiter package"),
    ("docs/resume_final_bullets.md", "Resume bullets"),
    ("docs/interview_final_script.md", "Interview script"),
    ("docs/project_evidence_index.md", "Evidence index"),
]:
    artifact_path = root / rel
    with st.expander(label, expanded=False):
        st.markdown(artifact_path.read_text(encoding="utf-8") if artifact_path.exists() else "Missing artifact.")

st.caption("Only generated aggregate reports are displayed. Licensed WRDS raw rows are not shown or redistributed.")
