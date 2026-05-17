"""Shared Streamlit dashboard helpers."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def artifact_path(relative_path: str) -> Path:
    return ROOT / relative_path


@st.cache_data(show_spinner=False)
def read_csv(relative_path: str) -> pd.DataFrame:
    path = artifact_path(relative_path)
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    return pd.read_csv(path)


def require_artifact(df: pd.DataFrame, relative_path: str) -> bool:
    if df.empty:
        st.warning(f"Missing or empty artifact: `{relative_path}`. Run the upstream pipeline step first.")
        return False
    return True


def show_dataframe(df: pd.DataFrame, n: int = 200) -> None:
    if df.empty:
        st.info("No rows available.")
    else:
        st.dataframe(df.head(n), use_container_width=True)


def metric_cards(items: list[tuple[str, object, str | None]]) -> None:
    if not items:
        return
    cols = st.columns(min(len(items), 4))
    for i, (label, value, help_text) in enumerate(items):
        with cols[i % len(cols)]:
            st.metric(label, value, help=help_text)


def format_float(value: object, digits: int = 3) -> str:
    try:
        if pd.isna(value):
            return "NA"
        return f"{float(value):.{digits}f}"
    except Exception:
        return str(value)


def render_page_header(title: str, caption: str) -> None:
    st.title(title)
    st.caption(caption)
    st.divider()
