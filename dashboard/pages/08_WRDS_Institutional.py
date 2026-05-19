from __future__ import annotations

from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DASHBOARD_DIR = Path(__file__).resolve().parents[1]
for _path in (_PROJECT_ROOT, _DASHBOARD_DIR):
    _path_str = str(_path)
    if _path_str not in sys.path:
        sys.path.insert(0, _path_str)

import pandas as pd
import streamlit as st

try:
    from dashboard.common import render_page_header, show_dataframe
except Exception:  # pragma: no cover - dashboard fallback
    def render_page_header(title: str, subtitle: str = "") -> None:
        st.title(title)
        if subtitle:
            st.caption(subtitle)

    def show_dataframe(frame: pd.DataFrame, *_, **__) -> None:
        st.dataframe(frame, width="stretch")


ROOT = _PROJECT_ROOT


def read_csv(path: str) -> pd.DataFrame:
    full = ROOT / path
    if not full.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(full)
    except Exception:
        return pd.DataFrame()


render_page_header(
    "WRDS Institutional",
    "v1.1/v1.2/v1.3 aggregate-only WRDS signal, portfolio, risk, and validation diagnostics.",
)

st.info(
    "Licensed WRDS raw rows are not shown here. This page reads only aggregate derived diagnostics. "
    "The output is not a market-beating claim and not a live-trading claim."
)

summary = read_csv("data/processed/wrds_validation_dashboard/wrds_validation_dashboard_summary.csv")
cards = read_csv("data/processed/wrds_validation_dashboard/wrds_dashboard_cards.csv")
release_acceptance = read_csv("docs/v1_3_release_acceptance_summary.csv")
wrds_signal_panel = read_csv("data/processed/wrds_comparison/public_vs_wrds_panel_summary.csv")
wrds_portfolio = read_csv("data/processed/wrds_portfolio_risk/wrds_portfolio_metrics.csv")
portfolio_comparison = read_csv("data/processed/wrds_portfolio_risk/public_vs_wrds_portfolio_comparison.csv")

if not cards.empty:
    cols = st.columns(min(3, len(cards)))
    for idx, (_, row) in enumerate(cards.iterrows()):
        with cols[idx % len(cols)]:
            st.metric(str(row.get("card", "metric")), str(row.get("value", "")))
            st.caption(str(row.get("interpretation", "")))

st.subheader("v1.3 release acceptance")
show_dataframe(release_acceptance)

st.subheader("WRDS validation/dashboard summary")
show_dataframe(summary)

st.subheader("Public-vs-WRDS signal panel")
show_dataframe(wrds_signal_panel)

st.subheader("WRDS portfolio metrics")
show_dataframe(wrds_portfolio)

st.subheader("Public-vs-WRDS portfolio comparison")
show_dataframe(portfolio_comparison)
