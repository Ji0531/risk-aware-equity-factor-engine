"""Aggregate-only WRDS visual report generation.

The plots generated here are based on derived CSV diagnostics such as portfolio
metrics, cumulative wealth, daily returns, rebalance diagnostics, signal IC, and
acceptance summaries.  The module does not read or display raw WRDS licensed rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from datetime import datetime, timezone
import json
import math
import shutil
import os

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml


COST_TIER_ORDER = ["gross", "linear_net", "spread_net", "impact_net", "capacity_adjusted"]


@dataclass(frozen=True)
class VisualReportConfig:
    # ``portfolio_dir``/``signal_dir`` are the current concise names.
    # ``wrds_portfolio_dir``/``wrds_signal_dir`` are accepted for older tests,
    # notebooks, and configs. __post_init__ keeps both aliases synchronized.
    portfolio_dir: Path | None = None
    signal_dir: Path | None = None
    wrds_portfolio_dir: Path | None = None
    wrds_signal_dir: Path | None = None
    output_dir: Path = Path("data/processed/wrds_portfolio_risk/plots")
    docs_dir: Path = Path("docs")
    report_path: Path | None = None
    cost_tier: str = "gross"
    max_strategies: int = 12
    dpi: int = 150
    figsize_wide: tuple[float, float] = (11.0, 6.2)
    figsize_bar: tuple[float, float] = (10.0, 5.8)

    def __post_init__(self) -> None:
        portfolio = Path(self.portfolio_dir or self.wrds_portfolio_dir or "data/processed/wrds_portfolio_risk")
        signal = Path(self.signal_dir or self.wrds_signal_dir or "data/processed/signals_wrds_full")
        object.__setattr__(self, "portfolio_dir", portfolio)
        object.__setattr__(self, "wrds_portfolio_dir", portfolio)
        object.__setattr__(self, "signal_dir", signal)
        object.__setattr__(self, "wrds_signal_dir", signal)
        object.__setattr__(self, "output_dir", Path(self.output_dir))
        object.__setattr__(self, "docs_dir", Path(self.docs_dir))
        object.__setattr__(self, "report_path", Path(self.report_path) if self.report_path else Path(self.output_dir) / "wrds_visual_report.md")


def load_config(path: str | Path | None = None) -> VisualReportConfig:
    if path is None:
        return VisualReportConfig()
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Visual report config not found: {p}")
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {}) or {}
    plot = raw.get("plot", {}) or {}
    report = raw.get("report", {}) or {}

    # Accept both the new concise names and earlier WRDS-specific names so older
    # configs continue to work.
    portfolio_dir = paths.get("portfolio_dir", paths.get("wrds_portfolio_dir", "data/processed/wrds_portfolio_risk"))
    signal_dir = paths.get("signal_dir", paths.get("wrds_signal_dir", "data/processed/signals_wrds_full"))
    output_dir = paths.get("output_dir", "data/processed/wrds_portfolio_risk/plots")
    report_path = paths.get("report_path", str(Path(output_dir) / "wrds_visual_report.md"))
    cost_tier = plot.get("cost_tier", report.get("cost_tier_primary", "gross"))

    return VisualReportConfig(
        portfolio_dir=Path(portfolio_dir),
        signal_dir=Path(signal_dir),
        output_dir=Path(output_dir),
        report_path=Path(report_path),
        cost_tier=str(cost_tier),
        max_strategies=int(plot.get("max_strategies", report.get("max_strategies", 12))),
        dpi=int(plot.get("dpi", 150)),
        figsize_wide=tuple(plot.get("figsize_wide", [11.0, 6.2])),  # type: ignore[arg-type]
        figsize_bar=tuple(plot.get("figsize_bar", [10.0, 5.8])),  # type: ignore[arg-type]
    )


def read_csv(path: Path, parse_dates: list[str] | None = None) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        return pd.read_csv(path, parse_dates=parse_dates)
    except Exception:
        return pd.DataFrame()


def compute_drawdowns(wealth: pd.DataFrame) -> pd.DataFrame:
    """Compute drawdowns from long-form cumulative wealth data."""
    required = {"strategy", "cost_tier", "trade_date", "wealth"}
    if wealth.empty or not required.issubset(wealth.columns):
        return pd.DataFrame()
    frame = wealth.copy()
    frame["trade_date"] = pd.to_datetime(frame["trade_date"])
    frame["wealth"] = pd.to_numeric(frame["wealth"], errors="coerce")
    frame = frame.dropna(subset=["strategy", "cost_tier", "trade_date", "wealth"])
    frame = frame.sort_values(["strategy", "cost_tier", "trade_date"])
    frame["running_peak"] = frame.groupby(["strategy", "cost_tier"])["wealth"].cummax()
    frame["drawdown"] = frame["wealth"] / frame["running_peak"] - 1.0
    return frame[["strategy", "cost_tier", "trade_date", "drawdown"]]


compute_drawdown = compute_drawdowns


def load_artifacts(cfg: VisualReportConfig) -> dict[str, pd.DataFrame]:
    pdir = cfg.portfolio_dir
    sdir = cfg.signal_dir
    return {
        "metrics": read_csv(pdir / "wrds_portfolio_metrics.csv"),
        "daily_returns": read_csv(pdir / "wrds_portfolio_daily_returns.csv", parse_dates=["trade_date"]),
        "wealth": read_csv(pdir / "wrds_portfolio_cumulative_wealth.csv", parse_dates=["trade_date"]),
        "rebalance": read_csv(pdir / "wrds_portfolio_rebalance_diagnostics.csv", parse_dates=["rebalance_date"]),
        "acceptance": read_csv(pdir / "wrds_portfolio_acceptance_summary.csv"),
        "public_vs_wrds": read_csv(pdir / "public_vs_wrds_portfolio_comparison.csv"),
        "signal_ic_summary": read_csv(sdir / "signal_ic_summary.csv"),
        "signal_turnover": read_csv(sdir / "signal_turnover.csv"),
        "signal_coverage": read_csv(sdir / "wrds_value_quality_coverage.csv"),
    }


def _numeric(frame: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = frame.copy()
    for col in cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    return out


def _cost_sort_key(value: str) -> int:
    try:
        return COST_TIER_ORDER.index(str(value))
    except ValueError:
        return len(COST_TIER_ORDER)


def _strategy_label(value: str) -> str:
    text = str(value).replace("wrds_rank_", "").replace("wrds_", "").replace("_long_only", "")
    return text.replace("_", " ").title()


def _save(fig: plt.Figure, path: Path, dpi: int) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def _select_cost(metrics: pd.DataFrame, cost_tier: str) -> pd.DataFrame:
    if metrics.empty or "cost_tier" not in metrics.columns:
        return pd.DataFrame()
    view = metrics.loc[metrics["cost_tier"].astype(str) == cost_tier].copy()
    return _numeric(view, ["annualized_return", "annualized_volatility", "sharpe", "max_drawdown", "ending_wealth", "var_95", "es_95", "var_99", "es_99"])


def plot_cumulative_wealth(wealth: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if wealth.empty or not {"strategy", "cost_tier", "trade_date", "wealth"}.issubset(wealth.columns):
        return None
    view = wealth.loc[wealth["cost_tier"].astype(str) == cfg.cost_tier].copy()
    if view.empty:
        return None
    view["wealth"] = pd.to_numeric(view["wealth"], errors="coerce")
    fig, ax = plt.subplots(figsize=cfg.figsize_wide)
    for strategy, g in view.groupby("strategy", sort=True):
        g = g.sort_values("trade_date")
        ax.plot(g["trade_date"], g["wealth"], label=_strategy_label(strategy), linewidth=1.7)
    ax.set_title(f"WRDS cumulative wealth ({cfg.cost_tier})")
    ax.set_ylabel("Wealth, initial value = 1")
    ax.set_xlabel("Date")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    path = Path(_save(fig, cfg.output_dir / f"cumulative_wealth_{cfg.cost_tier}.png", cfg.dpi))
    legacy = cfg.output_dir / "cumulative_wealth.png"
    if not legacy.exists():
        shutil.copyfile(path, legacy)
    return str(path)


def plot_drawdown(wealth: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if wealth.empty or not {"strategy", "cost_tier", "trade_date", "wealth"}.issubset(wealth.columns):
        return None
    view = wealth.loc[wealth["cost_tier"].astype(str) == cfg.cost_tier].copy()
    if view.empty:
        return None
    view["wealth"] = pd.to_numeric(view["wealth"], errors="coerce")
    fig, ax = plt.subplots(figsize=cfg.figsize_wide)
    for strategy, g in view.groupby("strategy", sort=True):
        g = g.sort_values("trade_date")
        dd = g["wealth"] / g["wealth"].cummax() - 1.0
        ax.plot(g["trade_date"], dd, label=_strategy_label(strategy), linewidth=1.4)
    ax.set_title(f"WRDS drawdown ({cfg.cost_tier})")
    ax.set_ylabel("Drawdown")
    ax.set_xlabel("Date")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    path = Path(_save(fig, cfg.output_dir / f"drawdown_{cfg.cost_tier}.png", cfg.dpi))
    legacy = cfg.output_dir / "drawdown.png"
    if not legacy.exists():
        shutil.copyfile(path, legacy)
    return str(path)


def plot_metric_bar(metrics: pd.DataFrame, cfg: VisualReportConfig, metric: str, filename: str, title: str, *, pct: bool = False, ascending: bool = False) -> str | None:
    view = _select_cost(metrics, cfg.cost_tier)
    if view.empty or metric not in view.columns:
        return None
    view = view.dropna(subset=[metric]).sort_values(metric, ascending=ascending).head(cfg.max_strategies)
    if view.empty:
        return None
    values = view[metric] * (100.0 if pct else 1.0)
    labels = [_strategy_label(x) for x in view["strategy"]]
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.barh(labels, values)
    ax.set_title(f"{title} ({cfg.cost_tier})")
    ax.set_xlabel("Percent" if pct else metric)
    ax.grid(True, axis="x", alpha=0.3)
    return _save(fig, cfg.output_dir / filename, cfg.dpi)


def plot_return_vs_volatility(metrics: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    view = _select_cost(metrics, cfg.cost_tier)
    needed = {"strategy", "annualized_return", "annualized_volatility", "sharpe"}
    if view.empty or not needed.issubset(view.columns):
        return None
    view = view.dropna(subset=["annualized_return", "annualized_volatility"])
    if view.empty:
        return None
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.scatter(view["annualized_volatility"] * 100.0, view["annualized_return"] * 100.0, s=80)
    for _, row in view.iterrows():
        ax.annotate(_strategy_label(row["strategy"]), (row["annualized_volatility"] * 100.0, row["annualized_return"] * 100.0), xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set_title(f"Return vs volatility ({cfg.cost_tier})")
    ax.set_xlabel("Annualized volatility (%)")
    ax.set_ylabel("Annualized return (%)")
    ax.grid(True, alpha=0.3)
    return _save(fig, cfg.output_dir / "return_vs_volatility.png", cfg.dpi)


def plot_cost_tier_metric(metrics: pd.DataFrame, cfg: VisualReportConfig, metric: str, filename: str, title: str, *, pct: bool = False) -> str | None:
    if metrics.empty or not {"strategy", "cost_tier", metric}.issubset(metrics.columns):
        return None
    frame = _numeric(metrics, [metric])
    top = frame.loc[frame["cost_tier"].astype(str) == "gross"].sort_values(metric, ascending=False).head(min(8, cfg.max_strategies))["strategy"].tolist()
    view = frame.loc[frame["strategy"].isin(top)].copy()
    if view.empty:
        return None
    view["cost_order"] = view["cost_tier"].astype(str).map(_cost_sort_key)
    fig, ax = plt.subplots(figsize=cfg.figsize_wide)
    for strategy, g in view.groupby("strategy", sort=True):
        g = g.sort_values("cost_order")
        y = g[metric] * (100.0 if pct else 1.0)
        ax.plot(g["cost_tier"], y, marker="o", label=_strategy_label(strategy), linewidth=1.5)
    ax.set_title(title)
    ax.set_ylabel("Percent" if pct else metric)
    ax.set_xlabel("Cost tier")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, ncol=2)
    return _save(fig, cfg.output_dir / filename, cfg.dpi)


def plot_var_es(metrics: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    view = _select_cost(metrics, cfg.cost_tier)
    needed = [c for c in ["var_95", "es_95", "var_99", "es_99"] if c in view.columns]
    if view.empty or not needed:
        return None
    view = view.dropna(subset=needed, how="all").sort_values("sharpe", ascending=False).head(cfg.max_strategies)
    if view.empty:
        return None
    x = np.arange(len(view))
    width = 0.8 / len(needed)
    fig, ax = plt.subplots(figsize=cfg.figsize_wide)
    for i, col in enumerate(needed):
        ax.bar(x + i * width, view[col] * 100.0, width=width, label=col.upper())
    ax.set_xticks(x + width * (len(needed) - 1) / 2)
    ax.set_xticklabels([_strategy_label(s) for s in view["strategy"]], rotation=30, ha="right")
    ax.set_title(f"Tail risk comparison ({cfg.cost_tier})")
    ax.set_ylabel("Daily loss threshold / tail mean (%)")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    return _save(fig, cfg.output_dir / "var_es_comparison.png", cfg.dpi)


def plot_turnover(rebalance: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if rebalance.empty or not {"strategy", "one_way_turnover"}.issubset(rebalance.columns):
        return None
    frame = rebalance.copy()
    frame["one_way_turnover"] = pd.to_numeric(frame["one_way_turnover"], errors="coerce")
    view = frame.groupby("strategy", as_index=False)["one_way_turnover"].mean().dropna().sort_values("one_way_turnover", ascending=False).head(cfg.max_strategies)
    if view.empty:
        return None
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.barh([_strategy_label(s) for s in view["strategy"]], view["one_way_turnover"] * 100.0)
    ax.set_title("Average one-way turnover by strategy")
    ax.set_xlabel("Average one-way turnover (%)")
    ax.grid(True, axis="x", alpha=0.3)
    return _save(fig, cfg.output_dir / "turnover_by_strategy.png", cfg.dpi)


def plot_ic_summary(ic: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if ic.empty or not {"signal", "horizon_months", "rank_ic_mean"}.issubset(ic.columns):
        return None
    frame = _numeric(ic, ["horizon_months", "rank_ic_mean", "rank_ic_t_stat"])
    horizons = sorted(frame["horizon_months"].dropna().unique())
    signals = sorted(frame["signal"].dropna().astype(str).unique())
    if not horizons or not signals:
        return None
    pivot = frame.pivot_table(index="signal", columns="horizon_months", values="rank_ic_mean", aggfunc="mean").reindex(signals)
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    im = ax.imshow(pivot.fillna(0.0).to_numpy(), aspect="auto")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels([str(int(x)) if float(x).is_integer() else str(x) for x in pivot.columns])
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels([s.replace("_z", "").replace("_", " ").title() for s in pivot.index])
    ax.set_title("Signal rank IC by horizon")
    ax.set_xlabel("Forward horizon, months")
    ax.set_ylabel("Signal")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = pivot.iloc[i, j]
            if pd.notna(value):
                ax.text(j, i, f"{value:.3f}", ha="center", va="center", fontsize=8)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    return _save(fig, cfg.output_dir / "ic_rank_heatmap.png", cfg.dpi)


def plot_ic_bar(ic: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if ic.empty or not {"signal", "rank_ic_mean"}.issubset(ic.columns):
        return None
    frame = _numeric(ic, ["rank_ic_mean"])
    view = frame.groupby("signal", as_index=False)["rank_ic_mean"].mean().sort_values("rank_ic_mean", ascending=False)
    if view.empty:
        return None
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.barh([s.replace("_z", "").replace("_", " ").title() for s in view["signal"]], view["rank_ic_mean"])
    ax.set_title("Average rank IC by signal")
    ax.set_xlabel("Average rank IC")
    ax.grid(True, axis="x", alpha=0.3)
    return _save(fig, cfg.output_dir / "ic_summary_rank_ic.png", cfg.dpi)


def plot_public_vs_wrds(comparison: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if comparison.empty or not {"route", "sharpe", "annualized_return", "max_drawdown"}.issubset(comparison.columns):
        return None
    frame = _numeric(comparison, ["sharpe", "annualized_return", "max_drawdown"])
    labels = frame["route"].astype(str).str.replace("_", " ").str.title()
    x = np.arange(len(frame))
    width = 0.25
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.bar(x - width, frame["sharpe"], width=width, label="Sharpe")
    ax.bar(x, frame["annualized_return"], width=width, label="Annualized return")
    ax.bar(x + width, frame["max_drawdown"], width=width, label="Max drawdown")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right")
    ax.set_title("Public MVP vs WRDS institutional best-current comparison")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8)
    return _save(fig, cfg.output_dir / "public_vs_wrds.png", cfg.dpi)


def plot_acceptance(acceptance: pd.DataFrame, cfg: VisualReportConfig) -> str | None:
    if acceptance.empty or not {"gate", "passed"}.issubset(acceptance.columns):
        return None
    frame = acceptance.copy()
    frame["passed_num"] = frame["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int)
    fig, ax = plt.subplots(figsize=cfg.figsize_bar)
    ax.barh(frame["gate"].astype(str), frame["passed_num"])
    ax.set_xlim(0, 1)
    ax.set_title("WRDS portfolio acceptance gates")
    ax.set_xlabel("Passed = 1")
    ax.grid(True, axis="x", alpha=0.3)
    return _save(fig, cfg.output_dir / "acceptance_gates.png", cfg.dpi)


def build_summary(artifacts: dict[str, pd.DataFrame], cfg: VisualReportConfig) -> pd.DataFrame:
    metrics = artifacts.get("metrics", pd.DataFrame())
    acceptance = artifacts.get("acceptance", pd.DataFrame())
    rows: list[dict[str, Any]] = []
    if not metrics.empty:
        m = _select_cost(metrics, cfg.cost_tier)
        if not m.empty and "sharpe" in m.columns:
            best_sharpe = m.sort_values("sharpe", ascending=False).iloc[0]
            rows.append({"item": "best_sharpe_strategy", "value": best_sharpe.get("strategy"), "detail": float(best_sharpe.get("sharpe", np.nan))})
        if not m.empty and "annualized_return" in m.columns:
            best_ret = m.sort_values("annualized_return", ascending=False).iloc[0]
            rows.append({"item": "best_return_strategy", "value": best_ret.get("strategy"), "detail": float(best_ret.get("annualized_return", np.nan))})
    if not acceptance.empty and "passed" in acceptance.columns:
        passed = int(acceptance["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum())
        rows.append({"item": "acceptance_passed", "value": f"{passed}/{len(acceptance)}", "detail": "aggregate gates"})
    for name, frame in artifacts.items():
        if not frame.empty:
            rows.append({"item": f"{name}_rows", "value": len(frame), "detail": "aggregate artifact rows"})
    return pd.DataFrame(rows)


def _markdown_table(frame: pd.DataFrame, max_rows: int = 20) -> str:
    if frame.empty:
        return "No rows available."
    view = frame.head(max_rows).copy()
    cols = [str(c) for c in view.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in view.iterrows():
        cells = []
        for col in view.columns:
            value = row[col]
            if isinstance(value, float):
                cells.append(f"{value:.6g}")
            else:
                cells.append(str(value).replace("|", "/").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    if len(frame) > max_rows:
        lines.append(f"\n_Showing first {max_rows} of {len(frame)} rows._")
    return "\n".join(lines)


def build_markdown_report(cfg: VisualReportConfig, artifacts: dict[str, pd.DataFrame], plot_paths: dict[str, str | None], summary: pd.DataFrame) -> str:
    metrics = artifacts.get("metrics", pd.DataFrame())
    comparison = artifacts.get("public_vs_wrds", pd.DataFrame())
    acceptance = artifacts.get("acceptance", pd.DataFrame())
    rel = lambda path: os.path.relpath(str(Path(path)), start=str(cfg.report_path.parent)) if path else ""

    lines = [
        "# WRDS Visual Report",
        "",
        "This report visualizes aggregate WRDS portfolio, cost, signal, risk, and acceptance diagnostics.",
        "It is not a market-beating claim, not investment advice, and not a live-trading claim.",
        "Licensed WRDS raw rows are not shown or redistributed.",
        "",
        "## Summary",
        "",
        _markdown_table(summary, max_rows=30),
        "",
    ]
    sections = [
        ("Cumulative wealth", "cumulative_wealth"),
        ("Drawdown", "drawdown"),
        ("Sharpe comparison", "sharpe_bar"),
        ("Annualized return comparison", "annualized_return_bar"),
        ("Return vs volatility", "return_vs_volatility"),
        ("Sharpe by cost tier", "cost_tier_sharpe"),
        ("Annualized return by cost tier", "cost_tier_return"),
        ("Tail risk", "var_es_comparison"),
        ("Turnover", "turnover_by_strategy"),
        ("Signal IC heatmap", "ic_rank_heatmap"),
        ("Average signal IC", "ic_summary_rank_ic"),
        ("Public vs WRDS", "public_vs_wrds"),
        ("Acceptance gates", "acceptance_gates"),
    ]
    for title, key in sections:
        path = plot_paths.get(key)
        if path:
            lines.extend([f"## {title}", "", f"![{title}]({rel(path)})", ""])

    lines.extend([
        "## Top metric rows",
        "",
        _markdown_table(_numeric(metrics, ["sharpe"]).sort_values("sharpe", ascending=False) if not metrics.empty and "sharpe" in metrics.columns else metrics, max_rows=20),
        "",
        "## Public-vs-WRDS comparison",
        "",
        _markdown_table(comparison, max_rows=10),
        "",
        "## Acceptance summary",
        "",
        _markdown_table(acceptance, max_rows=20),
        "",
        "## Interpretation reminders",
        "",
        "- Low-volatility strength should be interpreted as risk-adjusted historical evidence, not a deployable live-trading claim.",
        "- Value's higher ending wealth should be discussed alongside its larger drawdown and tail risk.",
        "- Quality signal weakness is a research finding and should trigger sign/component/neutralization audits.",
        "- Public MVP results can look better because public data can be less strict; WRDS is stronger institutional evidence because of PIT, CRSP/Compustat/CCM, and delisting-aware lineage.",
    ])
    return "\n".join(lines) + "\n"


def run_visual_report(config_path: str | Path | VisualReportConfig | None = None) -> dict[str, Any]:
    cfg = config_path if isinstance(config_path, VisualReportConfig) else load_config(config_path)
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    cfg.report_path.parent.mkdir(parents=True, exist_ok=True)
    artifacts = load_artifacts(cfg)

    plot_fns: list[tuple[str, Callable[[], str | None]]] = [
        ("cumulative_wealth", lambda: plot_cumulative_wealth(artifacts["wealth"], cfg)),
        ("drawdown", lambda: plot_drawdown(artifacts["wealth"], cfg)),
        ("sharpe_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "sharpe", "sharpe_bar.png", "Sharpe ratio", ascending=False)),
        ("annualized_return_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "annualized_return", "annualized_return_bar.png", "Annualized return", pct=True, ascending=False)),
        ("max_drawdown_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "max_drawdown", "max_drawdown_bar.png", "Max drawdown", pct=True, ascending=True)),
        ("return_vs_volatility", lambda: plot_return_vs_volatility(artifacts["metrics"], cfg)),
        ("cost_tier_sharpe", lambda: plot_cost_tier_metric(artifacts["metrics"], cfg, "sharpe", "cost_tier_sharpe.png", "Sharpe by cost tier")),
        ("cost_tier_return", lambda: plot_cost_tier_metric(artifacts["metrics"], cfg, "annualized_return", "cost_tier_return.png", "Annualized return by cost tier", pct=True)),
        ("var_es_comparison", lambda: plot_var_es(artifacts["metrics"], cfg)),
        ("turnover_by_strategy", lambda: plot_turnover(artifacts["rebalance"], cfg)),
        ("ic_rank_heatmap", lambda: plot_ic_summary(artifacts["signal_ic_summary"], cfg)),
        ("ic_summary_rank_ic", lambda: plot_ic_bar(artifacts["signal_ic_summary"], cfg)),
        ("public_vs_wrds", lambda: plot_public_vs_wrds(artifacts["public_vs_wrds"], cfg)),
        ("acceptance_gates", lambda: plot_acceptance(artifacts["acceptance"], cfg)),
    ]
    plot_paths = {key: fn() for key, fn in plot_fns}
    summary = build_summary(artifacts, cfg)
    summary_path = cfg.output_dir / "wrds_visual_report_summary.csv"
    summary.to_csv(summary_path, index=False)
    report = build_markdown_report(cfg, artifacts, plot_paths, summary)
    cfg.report_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.report_path.write_text(report, encoding="utf-8")
    manifest_path = cfg.output_dir / "wrds_visual_manifest.json"
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "portfolio_dir": str(cfg.portfolio_dir),
        "signal_dir": str(cfg.signal_dir),
        "output_dir": str(cfg.output_dir),
        "cost_tier": cfg.cost_tier,
        "plots_created": int(sum(1 for value in plot_paths.values() if value)),
        "plots_requested": int(len(plot_paths)),
        "plot_paths": {k: v for k, v in plot_paths.items() if v},
        "license_safety_note": "Aggregate diagnostics only; licensed WRDS rows are not shown or redistributed.",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    return {
        "output_dir": str(cfg.output_dir),
        "report_path": str(cfg.report_path),
        "summary_path": str(summary_path),
        "manifest_path": str(manifest_path),
        "plots_created": int(sum(1 for value in plot_paths.values() if value)),
        "plots_requested": int(len(plot_paths)),
        "plot_paths": {k: v for k, v in plot_paths.items() if v},
    }


def generate_wrds_visual_report(cfg: VisualReportConfig | str | Path | None = None) -> dict[str, Any]:
    """Compatibility wrapper for tests, notebooks, and scripts."""
    if isinstance(cfg, VisualReportConfig):
        # run_visual_report expects a config path; duplicate its body with this object.
        cfg.output_dir.mkdir(parents=True, exist_ok=True)
        cfg.report_path.parent.mkdir(parents=True, exist_ok=True)
        artifacts = load_artifacts(cfg)
        plot_fns: list[tuple[str, Callable[[], str | None]]] = [
            ("cumulative_wealth", lambda: plot_cumulative_wealth(artifacts["wealth"], cfg)),
            ("drawdown", lambda: plot_drawdown(artifacts["wealth"], cfg)),
            ("sharpe_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "sharpe", "sharpe_bar.png", "Sharpe ratio", ascending=False)),
            ("annualized_return_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "annualized_return", "annualized_return_bar.png", "Annualized return", pct=True, ascending=False)),
            ("max_drawdown_bar", lambda: plot_metric_bar(artifacts["metrics"], cfg, "max_drawdown", "max_drawdown_bar.png", "Max drawdown", pct=True, ascending=True)),
            ("return_vs_volatility", lambda: plot_return_vs_volatility(artifacts["metrics"], cfg)),
            ("cost_tier_sharpe", lambda: plot_cost_tier_metric(artifacts["metrics"], cfg, "sharpe", "cost_tier_sharpe.png", "Sharpe by cost tier")),
            ("cost_tier_return", lambda: plot_cost_tier_metric(artifacts["metrics"], cfg, "annualized_return", "cost_tier_return.png", "Annualized return by cost tier", pct=True)),
            ("var_es_comparison", lambda: plot_var_es(artifacts["metrics"], cfg)),
            ("turnover_by_strategy", lambda: plot_turnover(artifacts["rebalance"], cfg)),
            ("ic_rank_heatmap", lambda: plot_ic_summary(artifacts["signal_ic_summary"], cfg)),
            ("ic_summary_rank_ic", lambda: plot_ic_bar(artifacts["signal_ic_summary"], cfg)),
            ("public_vs_wrds", lambda: plot_public_vs_wrds(artifacts["public_vs_wrds"], cfg)),
            ("acceptance_gates", lambda: plot_acceptance(artifacts["acceptance"], cfg)),
        ]
        plot_paths = {key: fn() for key, fn in plot_fns}
        summary = build_summary(artifacts, cfg)
        summary_path = cfg.output_dir / "wrds_visual_report_summary.csv"
        summary.to_csv(summary_path, index=False)
        report = build_markdown_report(cfg, artifacts, plot_paths, summary)
        cfg.report_path.write_text(report, encoding="utf-8")
        manifest_path = cfg.output_dir / "wrds_visual_manifest.json"
        manifest = {
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "portfolio_dir": str(cfg.portfolio_dir),
            "signal_dir": str(cfg.signal_dir),
            "output_dir": str(cfg.output_dir),
            "cost_tier": cfg.cost_tier,
            "plots_created": int(sum(1 for value in plot_paths.values() if value)),
            "plots_requested": int(len(plot_paths)),
            "plot_paths": {k: v for k, v in plot_paths.items() if v},
            "license_safety_note": "Aggregate diagnostics only; licensed WRDS rows are not shown or redistributed.",
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
        return {
            "output_dir": str(cfg.output_dir),
            "report_path": str(cfg.report_path),
            "summary_path": str(summary_path),
            "manifest_path": str(manifest_path),
            "plots_created": int(sum(1 for value in plot_paths.values() if value)),
            "plots_requested": int(len(plot_paths)),
            "plot_paths": {k: v for k, v in plot_paths.items() if v},
        }
    return run_visual_report(cfg)


def run_wrds_visual_report(
    portfolio_dir: str | Path = "data/processed/wrds_portfolio_risk",
    signal_dir: str | Path = "data/processed/signals_wrds_full",
    output_dir: str | Path | None = None,
    report_path: str | Path | None = None,
    cost_tier: str = "gross",
) -> dict[str, Any]:
    """Convenience wrapper matching the newer CLI naming convention."""
    output = Path(output_dir) if output_dir is not None else Path(portfolio_dir) / "plots"
    report = Path(report_path) if report_path is not None else output / "wrds_visual_report.md"
    cfg = VisualReportConfig(
        portfolio_dir=Path(portfolio_dir),
        signal_dir=Path(signal_dir),
        output_dir=output,
        report_path=report,
        cost_tier=cost_tier,
    )
    result = run_visual_report(cfg)

    # CSV manifest for dashboards that prefer tabular metadata over JSON.
    plot_paths = result.get("plot_paths", {}) or {}
    rows = [
        {"plot_key": key, "path": path, "filename": Path(path).name, "title": key.replace("_", " ").title()}
        for key, path in plot_paths.items()
    ]
    manifest_csv = output / "plot_manifest.csv"
    pd.DataFrame(rows).to_csv(manifest_csv, index=False)
    result["manifest"] = str(manifest_csv)
    result["plots_generated"] = int(result.get("plots_created", 0))
    result["plots_skipped"] = int(result.get("plots_requested", 0)) - int(result.get("plots_created", 0))
    return result
