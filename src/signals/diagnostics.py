"""Signal diagnostics such as IC, quintile spread, and turnover."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SignalDiagnosticsResult:
    """Paths and summary objects produced by the diagnostics runner."""

    output_dir: Path
    ic_summary: pd.DataFrame
    ic_by_date: pd.DataFrame
    quintile_spreads: pd.DataFrame
    missingness: pd.DataFrame
    correlations: pd.DataFrame
    turnover: pd.DataFrame
    diagnostic_panel: pd.DataFrame


def information_coefficient(
    df: pd.DataFrame,
    signal_col: str,
    forward_return_col: str,
    date_col: str = "signal_date",
    method: str = "pearson",
) -> pd.DataFrame:
    """Compute cross-sectional IC by date."""
    rows = []
    for dt, x in df.groupby(date_col, dropna=False):
        valid = x[[signal_col, forward_return_col]].dropna()
        if len(valid) < 3:
            ic = float("nan")
        else:
            ic = valid[signal_col].corr(valid[forward_return_col], method=method)
        rows.append({date_col: dt, f"{method}_ic": ic, "n": len(valid)})
    return pd.DataFrame(rows)


def select_month_end_rows(
    df: pd.DataFrame,
    date_col: str,
) -> pd.DataFrame:
    """Keep rows whose date is the last available trading date of that month."""
    out = df.copy()
    out[date_col] = pd.to_datetime(out[date_col])
    dates = out[date_col].drop_duplicates().sort_values()
    if dates.empty:
        return out.iloc[0:0].copy()
    month_ends = set(dates.groupby(dates.dt.to_period("M")).max())
    return out[out[date_col].isin(month_ends)].copy()


def build_monthly_forward_returns(
    prices: pd.DataFrame,
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
    *,
    security_col: str = "security_id",
    date_col: str = "trade_date",
    price_col: str = "adj_close",
) -> pd.DataFrame:
    """Create forward returns from month-end adjusted closes.

    For a signal formed at month-end t, the 1m forward return is the return from
    the adjusted close at t to the adjusted close at the next month-end. This is
    a label for diagnostics only; it is never used to compute the signal.
    """
    required = {security_col, date_col, price_col}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"Missing columns for forward returns: {sorted(missing)}")
    monthly = select_month_end_rows(prices[[security_col, date_col, price_col]], date_col)
    monthly = monthly.rename(columns={date_col: "signal_date"}).copy()
    monthly["signal_date"] = pd.to_datetime(monthly["signal_date"])
    monthly = monthly.sort_values([security_col, "signal_date"])
    monthly[price_col] = pd.to_numeric(monthly[price_col], errors="coerce")
    for horizon in horizons_months:
        if horizon <= 0:
            raise ValueError("forward-return horizons must be positive")
        monthly[f"forward_return_{horizon}m"] = (
            monthly.groupby(security_col)[price_col].shift(-horizon) / monthly[price_col] - 1.0
        )
    keep = [security_col, "signal_date", *[f"forward_return_{h}m" for h in horizons_months]]
    return monthly[keep]


def signal_missingness(
    signals: pd.DataFrame,
    signal_cols: list[str],
    *,
    date_col: str = "signal_date",
) -> pd.DataFrame:
    """Return date-level missingness percentages for each signal column."""
    missing = [col for col in signal_cols if col not in signals.columns]
    if missing:
        raise ValueError(f"Missing signal columns: {missing}")
    rows: list[dict[str, object]] = []
    for dt, x in signals.groupby(date_col, dropna=False):
        for col in signal_cols:
            rows.append(
                {
                    date_col: dt,
                    "signal": col,
                    "n_total": int(len(x)),
                    "n_missing": int(x[col].isna().sum()),
                    "pct_missing": float(x[col].isna().mean()) if len(x) else float("nan"),
                }
            )
    return pd.DataFrame(rows)


def compute_ic_by_date(
    panel: pd.DataFrame,
    signal_cols: list[str],
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
    *,
    date_col: str = "signal_date",
) -> pd.DataFrame:
    """Compute Pearson and Spearman IC for every signal/horizon/date."""
    rows: list[dict[str, object]] = []
    for signal in signal_cols:
        if signal not in panel.columns:
            continue
        for horizon in horizons_months:
            fwd = f"forward_return_{horizon}m"
            if fwd not in panel.columns:
                continue
            for dt, x in panel.groupby(date_col, dropna=False):
                valid = x[[signal, fwd]].replace([np.inf, -np.inf], np.nan).dropna()
                pearson = valid[signal].corr(valid[fwd], method="pearson") if len(valid) >= 3 else np.nan
                spearman = valid[signal].corr(valid[fwd], method="spearman") if len(valid) >= 3 else np.nan
                rows.append(
                    {
                        date_col: dt,
                        "signal": signal,
                        "horizon_months": horizon,
                        "pearson_ic": pearson,
                        "spearman_rank_ic": spearman,
                        "n": int(len(valid)),
                    }
                )
    return pd.DataFrame(rows)


def summarize_ic(ic_by_date: pd.DataFrame) -> pd.DataFrame:
    """Summarize IC mean, volatility, t-stat, hit-rate, and observation count."""
    if ic_by_date.empty:
        return pd.DataFrame(
            columns=[
                "signal",
                "horizon_months",
                "pearson_mean",
                "pearson_t_stat",
                "rank_ic_mean",
                "rank_ic_t_stat",
                "rank_ic_hit_rate",
                "n_dates",
                "avg_names",
            ]
        )
    rows: list[dict[str, object]] = []
    for (signal, horizon), x in ic_by_date.groupby(["signal", "horizon_months"], dropna=False):
        pearson = x["pearson_ic"].dropna()
        rank = x["spearman_rank_ic"].dropna()
        p_std = pearson.std(ddof=1)
        r_std = rank.std(ddof=1)
        rows.append(
            {
                "signal": signal,
                "horizon_months": horizon,
                "pearson_mean": pearson.mean() if len(pearson) else np.nan,
                "pearson_t_stat": pearson.mean() / (p_std / np.sqrt(len(pearson))) if len(pearson) > 1 and p_std > 0 else np.nan,
                "rank_ic_mean": rank.mean() if len(rank) else np.nan,
                "rank_ic_t_stat": rank.mean() / (r_std / np.sqrt(len(rank))) if len(rank) > 1 and r_std > 0 else np.nan,
                "rank_ic_hit_rate": float((rank > 0).mean()) if len(rank) else np.nan,
                "n_dates": int(len(rank)),
                "avg_names": float(x["n"].mean()) if "n" in x else np.nan,
            }
        )
    return pd.DataFrame(rows).sort_values(["signal", "horizon_months"]).reset_index(drop=True)


def compute_quintile_spreads(
    panel: pd.DataFrame,
    signal_cols: list[str],
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
    *,
    date_col: str = "signal_date",
    min_names: int = 20,
) -> pd.DataFrame:
    """Compute top-minus-bottom quintile spreads by signal/date/horizon."""
    rows: list[dict[str, object]] = []
    for signal in signal_cols:
        if signal not in panel.columns:
            continue
        for horizon in horizons_months:
            fwd = f"forward_return_{horizon}m"
            if fwd not in panel.columns:
                continue
            for dt, x in panel.groupby(date_col, dropna=False):
                valid = x[[signal, fwd]].replace([np.inf, -np.inf], np.nan).dropna()
                if len(valid) < min_names or valid[signal].nunique() < 5:
                    continue
                ranks = valid[signal].rank(method="first")
                buckets = pd.qcut(ranks, q=5, labels=False, duplicates="drop")
                if buckets.nunique() < 5:
                    continue
                top = valid.loc[buckets == buckets.max(), fwd]
                bottom = valid.loc[buckets == buckets.min(), fwd]
                rows.append(
                    {
                        date_col: dt,
                        "signal": signal,
                        "horizon_months": horizon,
                        "top_quintile_mean": float(top.mean()),
                        "bottom_quintile_mean": float(bottom.mean()),
                        "top_minus_bottom": float(top.mean() - bottom.mean()),
                        "n": int(len(valid)),
                    }
                )
    return pd.DataFrame(rows)


def compute_signal_correlations(
    signals: pd.DataFrame,
    signal_cols: list[str],
    *,
    date_col: str = "signal_date",
) -> pd.DataFrame:
    """Average cross-sectional signal correlation matrix across dates."""
    available = [col for col in signal_cols if col in signals.columns]
    if len(available) < 2:
        return pd.DataFrame(columns=["signal_x", "signal_y", "avg_corr", "n_dates"])
    corrs: list[pd.DataFrame] = []
    for dt, x in signals.groupby(date_col, dropna=False):
        valid = x[available].replace([np.inf, -np.inf], np.nan)
        usable_cols = [col for col in available if valid[col].count() >= 3]
        if len(usable_cols) < 2:
            continue
        matrix = valid[usable_cols].corr()
        rows = [
            {"signal_x": ix, "signal_y": col, "corr": matrix.loc[ix, col], date_col: dt}
            for ix in matrix.index
            for col in matrix.columns
            if pd.notna(matrix.loc[ix, col])
        ]
        if rows:
            corrs.append(pd.DataFrame(rows))
    if not corrs:
        return pd.DataFrame(columns=["signal_x", "signal_y", "avg_corr", "n_dates"])
    all_corrs = pd.concat(corrs, ignore_index=True)
    return (
        all_corrs.groupby(["signal_x", "signal_y"], as_index=False)
        .agg(avg_corr=("corr", "mean"), n_dates=("corr", "count"))
        .sort_values(["signal_x", "signal_y"])
        .reset_index(drop=True)
    )


def compute_signal_turnover(
    signals: pd.DataFrame,
    signal_cols: list[str],
    *,
    security_col: str = "security_id",
    date_col: str = "signal_date",
) -> pd.DataFrame:
    """Approximate signal turnover as average absolute change in rank percentile."""
    rows: list[dict[str, object]] = []
    work = signals[[security_col, date_col, *[c for c in signal_cols if c in signals.columns]]].copy()
    work[date_col] = pd.to_datetime(work[date_col])
    for signal in signal_cols:
        if signal not in work.columns:
            continue
        ranks = work.groupby(date_col, dropna=False)[signal].rank(pct=True)
        tmp = work[[security_col, date_col]].copy()
        tmp["rank_pct"] = ranks
        tmp = tmp.sort_values([security_col, date_col])
        delta = tmp.groupby(security_col)["rank_pct"].diff().abs()
        rows.append(
            {
                "signal": signal,
                "avg_abs_rank_change": float(delta.mean()) if delta.notna().any() else np.nan,
                "median_abs_rank_change": float(delta.median()) if delta.notna().any() else np.nan,
                "n_changes": int(delta.notna().sum()),
            }
        )
    return pd.DataFrame(rows)


def run_signal_diagnostics(
    signals: pd.DataFrame,
    prices: pd.DataFrame,
    *,
    output_dir: str | Path = "data/processed/signals",
    signal_cols: list[str] | None = None,
    horizons_months: list[int] | tuple[int, ...] = (1, 3, 6, 12),
    min_names_for_spread: int = 20,
) -> SignalDiagnosticsResult:
    """Run Week 3 signal diagnostics and persist CSV outputs."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    signal_cols = signal_cols or [
        "momentum_z",
        "lowvol_z",
        "liquidity_z",
        "value_z",
        "quality_z",
        "composite_score",
    ]
    available_signal_cols = [col for col in signal_cols if col in signals.columns]
    sig = signals.copy()
    sig["signal_date"] = pd.to_datetime(sig["signal_date"])
    fwd = build_monthly_forward_returns(prices, horizons_months)
    panel = sig.merge(fwd, on=["security_id", "signal_date"], how="left")

    missingness = signal_missingness(sig, available_signal_cols)
    ic_by_date = compute_ic_by_date(panel, available_signal_cols, horizons_months)
    ic_summary = summarize_ic(ic_by_date)
    spreads = compute_quintile_spreads(
        panel,
        available_signal_cols,
        horizons_months,
        min_names=min_names_for_spread,
    )
    correlations = compute_signal_correlations(sig, available_signal_cols)
    turnover = compute_signal_turnover(sig, available_signal_cols)

    sig.to_csv(output_path / "factor_signals_monthly.csv", index=False)
    panel.to_csv(output_path / "signal_diagnostic_panel.csv", index=False)
    missingness.to_csv(output_path / "signal_missingness.csv", index=False)
    ic_by_date.to_csv(output_path / "signal_ic_by_date.csv", index=False)
    ic_summary.to_csv(output_path / "signal_ic_summary.csv", index=False)
    spreads.to_csv(output_path / "quintile_spreads.csv", index=False)
    correlations.to_csv(output_path / "signal_correlations.csv", index=False)
    turnover.to_csv(output_path / "signal_turnover.csv", index=False)

    return SignalDiagnosticsResult(
        output_dir=output_path,
        ic_summary=ic_summary,
        ic_by_date=ic_by_date,
        quintile_spreads=spreads,
        missingness=missingness,
        correlations=correlations,
        turnover=turnover,
        diagnostic_panel=panel,
    )
