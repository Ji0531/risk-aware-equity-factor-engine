"""Performance metrics for walk-forward and baseline backtests."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


TRADING_DAYS_PER_YEAR = 252


def cumulative_returns(returns: pd.Series) -> pd.Series:
    """Return cumulative wealth path starting at 1.0."""
    clean = returns.fillna(0.0).astype(float)
    return (1.0 + clean).cumprod()


def max_drawdown(returns: pd.Series) -> float:
    """Compute maximum drawdown as a negative number."""
    wealth = cumulative_returns(returns)
    if wealth.empty:
        return float("nan")
    drawdown = wealth / wealth.cummax() - 1.0
    return float(drawdown.min())


def annualized_return(returns: pd.Series, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Geometric annualized return."""
    clean = returns.dropna().astype(float)
    if clean.empty:
        return float("nan")
    total = float((1.0 + clean).prod())
    years = len(clean) / periods_per_year
    if years <= 0 or total <= 0:
        return float("nan")
    return total ** (1.0 / years) - 1.0


def annualized_volatility(returns: pd.Series, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized volatility."""
    clean = returns.dropna().astype(float)
    if len(clean) < 2:
        return float("nan")
    return float(clean.std(ddof=1) * math.sqrt(periods_per_year))


def sharpe_ratio(returns: pd.Series, rf_daily: float = 0.0, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized Sharpe ratio using daily excess returns."""
    clean = returns.dropna().astype(float) - rf_daily
    if len(clean) < 2:
        return float("nan")
    vol = clean.std(ddof=1)
    if vol == 0 or np.isnan(vol):
        return float("nan")
    return float(clean.mean() / vol * math.sqrt(periods_per_year))


def downside_deviation(returns: pd.Series, mar_daily: float = 0.0, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized downside deviation."""
    clean = returns.dropna().astype(float)
    downside = (clean - mar_daily).clip(upper=0.0)
    if len(downside) < 2:
        return float("nan")
    return float(np.sqrt((downside**2).mean()) * math.sqrt(periods_per_year))


def sortino_ratio(returns: pd.Series, mar_daily: float = 0.0, periods_per_year: int = TRADING_DAYS_PER_YEAR) -> float:
    """Annualized Sortino ratio."""
    clean = returns.dropna().astype(float)
    dd = downside_deviation(clean, mar_daily=mar_daily, periods_per_year=periods_per_year)
    if dd == 0 or np.isnan(dd):
        return float("nan")
    return float((clean.mean() - mar_daily) * periods_per_year / dd)


def compute_performance_metrics(
    returns: pd.Series,
    turnover: pd.Series | None = None,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
) -> dict[str, float]:
    """Compute the Week 4 baseline performance metric set."""
    clean = returns.dropna().astype(float)
    ann_ret = annualized_return(clean, periods_per_year=periods_per_year)
    ann_vol = annualized_volatility(clean, periods_per_year=periods_per_year)
    mdd = max_drawdown(clean)
    calmar = ann_ret / abs(mdd) if mdd and not np.isnan(mdd) and mdd < 0 else float("nan")
    metrics = {
        "n_days": float(len(clean)),
        "annualized_return": ann_ret,
        "annualized_volatility": ann_vol,
        "sharpe": sharpe_ratio(clean, periods_per_year=periods_per_year),
        "sortino": sortino_ratio(clean, periods_per_year=periods_per_year),
        "max_drawdown": mdd,
        "calmar": calmar,
        "ending_wealth": float(cumulative_returns(clean).iloc[-1]) if not clean.empty else float("nan"),
    }
    if turnover is not None and not turnover.empty:
        metrics["avg_one_way_turnover"] = float(turnover.dropna().mean())
        metrics["max_one_way_turnover"] = float(turnover.dropna().max())
    return metrics
