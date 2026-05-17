"""Factor attribution utilities for FF5 + momentum regressions."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252
FACTOR_COLUMNS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")


@dataclass(frozen=True)
class OLSResult:
    """Small dependency-light OLS result container."""

    params: pd.Series
    t_stats: pd.Series
    r_squared: float
    residual_vol_annualized: float
    n_obs: int


def _ols(y: pd.Series, x: pd.DataFrame) -> OLSResult:
    """Fit OLS with an intercept using numpy linear algebra."""
    frame = pd.concat([y.rename("y"), x], axis=1).dropna()
    if frame.empty:
        raise ValueError("no observations available for OLS")
    y_arr = frame["y"].to_numpy(dtype=float)
    x_arr = frame.drop(columns="y").to_numpy(dtype=float)
    x_design = np.column_stack([np.ones(len(x_arr)), x_arr])
    names = ["alpha_daily", *frame.drop(columns="y").columns.tolist()]

    beta = np.linalg.lstsq(x_design, y_arr, rcond=None)[0]
    fitted = x_design @ beta
    resid = y_arr - fitted
    dof = max(len(y_arr) - x_design.shape[1], 1)
    sigma2 = float(np.sum(resid**2) / dof)
    xtx_inv = np.linalg.pinv(x_design.T @ x_design)
    se = np.sqrt(np.maximum(np.diag(xtx_inv) * sigma2, 0.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        t_stats = beta / se
    ss_tot = float(np.sum((y_arr - y_arr.mean()) ** 2))
    ss_res = float(np.sum(resid**2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    residual_vol = float(pd.Series(resid).std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)) if len(resid) > 1 else float("nan")
    return OLSResult(
        params=pd.Series(beta, index=names),
        t_stats=pd.Series(t_stats, index=names),
        r_squared=float(r2),
        residual_vol_annualized=residual_vol,
        n_obs=int(len(y_arr)),
    )


def prepare_factor_frame(factors: pd.DataFrame) -> pd.DataFrame:
    """Normalize factor benchmark table to daily decimal returns indexed by date."""
    if factors.empty:
        return pd.DataFrame(columns=["date", *FACTOR_COLUMNS, "rf"])
    out = factors.copy()
    if "factor_date" in out.columns and "date" not in out.columns:
        out = out.rename(columns={"factor_date": "date"})
    out["date"] = pd.to_datetime(out["date"])
    for col in [*FACTOR_COLUMNS, "rf"]:
        if col not in out.columns:
            out[col] = 0.0
        out[col] = pd.to_numeric(out[col], errors="coerce")
    return out[["date", *FACTOR_COLUMNS, "rf"]].sort_values("date")


def factor_attribution_full_sample(
    returns_long: pd.DataFrame,
    factors: pd.DataFrame,
    *,
    min_obs: int = 126,
) -> pd.DataFrame:
    """Run full-sample FF5+MOM regressions for each strategy/cost tier."""
    if returns_long.empty or factors.empty:
        return pd.DataFrame()
    factors = prepare_factor_frame(factors)
    panel = returns_long.merge(factors, on="date", how="left")
    rows: list[dict[str, object]] = []
    for (run_id, strategy, cost_tier), group in panel.groupby(["run_id", "strategy", "cost_tier"], sort=True):
        clean = group.dropna(subset=["return", *FACTOR_COLUMNS, "rf"]).copy()
        if len(clean) < min_obs:
            continue
        y = clean["return"].astype(float) - clean["rf"].astype(float)
        x = clean[list(FACTOR_COLUMNS)].astype(float)
        res = _ols(y, x)
        row: dict[str, object] = {
            "run_id": run_id,
            "strategy": strategy,
            "cost_tier": cost_tier,
            "n_obs": res.n_obs,
            "alpha_daily": float(res.params.get("alpha_daily", np.nan)),
            "alpha_annualized": float(res.params.get("alpha_daily", np.nan) * TRADING_DAYS_PER_YEAR),
            "alpha_t_stat": float(res.t_stats.get("alpha_daily", np.nan)),
            "r_squared": res.r_squared,
            "residual_vol_annualized": res.residual_vol_annualized,
        }
        for factor in FACTOR_COLUMNS:
            row[f"beta_{factor}"] = float(res.params.get(factor, np.nan))
            row[f"t_{factor}"] = float(res.t_stats.get(factor, np.nan))
        rows.append(row)
    return pd.DataFrame(rows)


def rolling_factor_attribution(
    returns_long: pd.DataFrame,
    factors: pd.DataFrame,
    *,
    window: int = 252,
    min_obs: int = 126,
    step: int = 21,
) -> pd.DataFrame:
    """Run rolling FF5+MOM regressions using fixed windows.

    ``step`` controls output density.  A value of 21 creates roughly monthly
    exposure snapshots while still using daily data inside each regression.
    """
    if returns_long.empty or factors.empty:
        return pd.DataFrame()
    factors = prepare_factor_frame(factors)
    panel = returns_long.merge(factors, on="date", how="left").sort_values("date")
    rows: list[dict[str, object]] = []
    for (run_id, strategy, cost_tier), group in panel.groupby(["run_id", "strategy", "cost_tier"], sort=True):
        g = group.dropna(subset=["return", *FACTOR_COLUMNS, "rf"]).sort_values("date").reset_index(drop=True)
        if len(g) < min_obs:
            continue
        for end in range(min_obs, len(g) + 1, step):
            start = max(0, end - window)
            win = g.iloc[start:end]
            if len(win) < min_obs:
                continue
            y = win["return"].astype(float) - win["rf"].astype(float)
            x = win[list(FACTOR_COLUMNS)].astype(float)
            try:
                res = _ols(y, x)
            except ValueError:
                continue
            row: dict[str, object] = {
                "date": win["date"].iloc[-1],
                "run_id": run_id,
                "strategy": strategy,
                "cost_tier": cost_tier,
                "n_obs": res.n_obs,
                "alpha_annualized": float(res.params.get("alpha_daily", np.nan) * TRADING_DAYS_PER_YEAR),
                "r_squared": res.r_squared,
                "residual_vol_annualized": res.residual_vol_annualized,
            }
            for factor in FACTOR_COLUMNS:
                row[f"beta_{factor}"] = float(res.params.get(factor, np.nan))
            rows.append(row)
    return pd.DataFrame(rows)
