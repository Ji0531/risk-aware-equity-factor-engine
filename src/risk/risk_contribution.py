"""Portfolio exposure, concentration, and risk contribution utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


def herfindahl(weights: pd.Series) -> float:
    """Return Herfindahl concentration index for portfolio weights."""
    clean = pd.to_numeric(weights, errors="coerce").fillna(0.0).astype(float)
    return float((clean**2).sum())


def concentration_by_rebalance(weights: pd.DataFrame) -> pd.DataFrame:
    """Compute concentration metrics for each run/rebalance."""
    if weights.empty:
        return pd.DataFrame()
    rows: list[dict[str, object]] = []
    for (run_id, date), group in weights.groupby(["run_id", "rebalance_date"], sort=True):
        w = pd.to_numeric(group["target_weight"], errors="coerce").fillna(0.0).astype(float)
        hhi = herfindahl(w)
        rows.append(
            {
                "run_id": run_id,
                "rebalance_date": date,
                "n_names": int((w.abs() > 1e-12).sum()),
                "gross_exposure": float(w.abs().sum()),
                "net_exposure": float(w.sum()),
                "herfindahl": hhi,
                "effective_n": float(1.0 / hhi) if hhi > 0 else float("nan"),
                "top_10_weight": float(w.abs().sort_values(ascending=False).head(10).sum()),
                "max_weight": float(w.max()) if len(w) else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def sector_exposures(weights: pd.DataFrame, security_master: pd.DataFrame) -> pd.DataFrame:
    """Aggregate target weights by sector and compute active sector exposure."""
    if weights.empty:
        return pd.DataFrame()
    sec = security_master.copy()
    if sec.empty:
        sec = pd.DataFrame({"security_id": weights["security_id"].unique(), "sector": "Unknown"})
    if "gics_sector" in sec.columns:
        sec["sector_final"] = sec["gics_sector"].fillna(sec.get("sector", "Unknown"))
    elif "sector" in sec.columns:
        sec["sector_final"] = sec["sector"].fillna("Unknown")
    else:
        sec["sector_final"] = "Unknown"
    sec = sec[["security_id", "sector_final"]].drop_duplicates("security_id")
    bench = sec["sector_final"].value_counts(normalize=True).rename("benchmark_weight").reset_index()
    bench = bench.rename(columns={"sector_final": "sector"})

    merged = weights.merge(sec, on="security_id", how="left")
    merged["sector"] = merged["sector_final"].fillna("Unknown")
    expo = (
        merged.groupby(["run_id", "rebalance_date", "sector"], sort=True)["target_weight"]
        .sum()
        .reset_index(name="sector_weight")
    )
    expo = expo.merge(bench, on="sector", how="left")
    expo["benchmark_weight"] = expo["benchmark_weight"].fillna(0.0)
    expo["active_weight"] = expo["sector_weight"] - expo["benchmark_weight"]
    return expo


def latest_security_risk_contribution(
    weights: pd.DataFrame,
    returns_wide: pd.DataFrame,
    security_master: pd.DataFrame,
    *,
    lookback_days: int = 252,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute latest security and sector contribution to portfolio variance.

    Risk contribution is reported as percent contribution to variance. It can be
    negative if a security hedges the rest of the portfolio, though long-only
    portfolios with positive correlations should mostly have non-negative values.
    """
    if weights.empty or returns_wide.empty:
        return pd.DataFrame(), pd.DataFrame()
    sec = security_master.copy()
    if sec.empty:
        sec = pd.DataFrame({"security_id": weights["security_id"].unique(), "sector": "Unknown"})
    if "gics_sector" in sec.columns:
        sec["sector"] = sec["gics_sector"].fillna(sec.get("sector", "Unknown"))
    elif "sector" not in sec.columns:
        sec["sector"] = "Unknown"
    sec = sec[["security_id", "sector"]].drop_duplicates("security_id")

    rows: list[dict[str, object]] = []
    for run_id, group in weights.groupby("run_id", sort=True):
        g = group.copy()
        g["rebalance_date"] = pd.to_datetime(g["rebalance_date"])
        last_date = g["rebalance_date"].max()
        last = g.loc[g["rebalance_date"] == last_date].copy()
        last = last.loc[pd.to_numeric(last["target_weight"], errors="coerce").fillna(0.0).abs() > 1e-12]
        if last.empty:
            continue
        names = [n for n in last["security_id"].astype(str) if n in returns_wide.columns]
        if not names:
            continue
        window = returns_wide.loc[returns_wide.index <= last_date, names].tail(lookback_days).fillna(0.0)
        if len(window) < 20:
            continue
        w = last.set_index("security_id")["target_weight"].reindex(names).fillna(0.0).astype(float)
        cov = window.cov().reindex(index=names, columns=names).fillna(0.0).to_numpy(dtype=float)
        w_arr = w.to_numpy(dtype=float)
        sigma_w = cov @ w_arr
        port_var = float(w_arr.T @ cov @ w_arr)
        if port_var <= 0 or np.isnan(port_var):
            continue
        contrib = w_arr * sigma_w / port_var
        for security_id, weight, rc in zip(names, w_arr, contrib):
            rows.append(
                {
                    "run_id": run_id,
                    "rebalance_date": last_date,
                    "security_id": security_id,
                    "target_weight": float(weight),
                    "risk_contribution_pct": float(rc),
                    "portfolio_vol_annualized": float(np.sqrt(port_var) * np.sqrt(TRADING_DAYS_PER_YEAR)),
                }
            )
    sec_rc = pd.DataFrame(rows)
    if sec_rc.empty:
        return sec_rc, pd.DataFrame()
    sec_rc = sec_rc.merge(sec, on="security_id", how="left")
    sec_rc["sector"] = sec_rc["sector"].fillna("Unknown")
    sector_rc = (
        sec_rc.groupby(["run_id", "rebalance_date", "sector"], sort=True)
        .agg(sector_weight=("target_weight", "sum"), sector_risk_contribution_pct=("risk_contribution_pct", "sum"))
        .reset_index()
    )
    return sec_rc, sector_rc
