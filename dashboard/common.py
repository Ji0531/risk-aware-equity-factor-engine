"""Small helpers used across the Streamlit dashboard."""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Iterable

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def artifact_path(relative_path: str | Path) -> Path:
    return ROOT / relative_path


def first_existing(paths: Iterable[str | Path]) -> Path | None:
    for raw in paths:
        path = artifact_path(raw)
        if path.exists() and path.stat().st_size > 0:
            return path
    return None


@st.cache_data(show_spinner=False)
def read_csv(relative_path: str) -> pd.DataFrame:
    path = artifact_path(relative_path)
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def read_csv_any(paths: tuple[str, ...]) -> pd.DataFrame:
    path = first_existing(paths)
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path)


def read_text_any(paths: tuple[str, ...]) -> str:
    path = first_existing(paths)
    if path is None:
        return ""
    return path.read_text(encoding="utf-8")


def source_label(paths: tuple[str, ...]) -> str:
    path = first_existing(paths)
    if path is None:
        return "missing"
    rel = path.relative_to(ROOT)
    if str(rel).startswith("demo_outputs"):
        return "demo aggregate outputs"
    return str(rel)


def page_header(title: str, subtitle: str | None = None) -> None:
    st.title(title)
    if subtitle:
        st.caption(subtitle)
    st.divider()


# Backward-compatible alias used by older pages.
def render_page_header(title: str, caption: str) -> None:
    page_header(title, caption)


def show_dataframe(df: pd.DataFrame, n: int = 200) -> None:
    if df.empty:
        st.info("No rows available yet.")
    else:
        st.dataframe(df.head(n), use_container_width=True)


def metric_cards(items: list[tuple[str, object, str | None]]) -> None:
    if not items:
        return
    cols = st.columns(min(len(items), 4))
    for i, (label, value, help_text) in enumerate(items):
        with cols[i % len(cols)]:
            st.metric(label, value, help=help_text)


def pct(value: object, digits: int = 1) -> str:
    try:
        return f"{float(value) * 100:.{digits}f}%"
    except Exception:
        return "—"


def num(value: object, digits: int = 3) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except Exception:
        return "—"


def nice_strategy(value: object) -> str:
    mapping = {
        "wrds_equal_weight": "Equal weight",
        "wrds_rank_composite_long_only": "Composite",
        "wrds_rank_lowvol_long_only": "Low-vol",
        "wrds_rank_momentum_long_only": "Momentum",
        "wrds_rank_quality_long_only": "Quality / profitability",
        "wrds_rank_value_long_only": "Value",
        "wrds_rank_liquidity_long_only": "Liquidity",
    }
    text = str(value)
    return mapping.get(text, text.replace("wrds_rank_", "").replace("_long_only", "").replace("_", " ").title())


def style_metric_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    out = df.copy()
    for col in ["annualized_return", "annualized_volatility", "max_drawdown", "var_95", "es_95", "var_99", "es_99"]:
        if col in out.columns:
            out[col] = out[col].map(lambda x: pct(x, 2))
    for col in ["sharpe", "ending_wealth"]:
        if col in out.columns:
            out[col] = out[col].map(lambda x: num(x, 3))
    if "strategy" in out.columns:
        out["strategy"] = out["strategy"].map(nice_strategy)
    return out


def missing_state(title: str, command: str | None = None) -> None:
    st.warning(title)
    if command:
        st.code(command, language="bash")
