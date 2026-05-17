"""Rule-based stress regime classification for Week 8.

The regime overlay is intentionally conservative.  It does not forecast alpha or
rotate factors.  It builds a point-in-time market stress state from information
available before the return being scaled: prior realized volatility, prior market
drawdown, and optional release-date-aware macro diagnostics such as VIXCLS,
BAA10Y, DGS10, and DGS3MO.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
import pandas as pd

from src.regime.time_utils import normalize_datetime64ns_column


TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class RegimeRuleConfig:
    """Parameters for rule-based regime detection."""

    realized_vol_21d_enabled: bool = True
    realized_vol_63d_enabled: bool = True
    market_drawdown_enabled: bool = True
    vix_proxy_enabled: bool = False
    credit_spread_enabled: bool = False
    term_spread_enabled: bool = False
    stress_vol_quantile: float = 0.90
    elevated_vol_quantile: float = 0.75
    stress_drawdown_threshold: float = -0.10
    elevated_drawdown_threshold: float = -0.05
    stress_vix_quantile: float = 0.90
    stress_credit_quantile: float = 0.90
    stress_term_spread_threshold: float = 0.00
    min_history_days: int = 252
    momentum_crash_drawdown_threshold: float = -0.10
    momentum_crash_rebound_21d_threshold: float = 0.05


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").astype(float)


def _expanding_quantile_prior(values: pd.Series, quantile: float, min_periods: int) -> pd.Series:
    """Expanding quantile using observations strictly before the current row."""
    clean = _numeric(values)
    # expanding().quantile is historical through the current row; shift(1) makes it prior-only.
    return clean.expanding(min_periods=min_periods).quantile(quantile).shift(1)


def build_market_proxy_from_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Build an equal-weight public-universe market proxy from ``prices_daily`` rows.

    Parameters
    ----------
    prices:
        DataFrame with at least ``trade_date``, ``security_id`` and ``ret_adj``.

    Returns
    -------
    DataFrame
        Daily market proxy with prior-only realized volatility and drawdown
        features.  The volatility and drawdown columns are safe to use for a
        decision applied to the same ``date`` because they are computed from
        returns strictly before that date.
    """
    required = {"trade_date", "security_id", "ret_adj"}
    missing = required.difference(prices.columns)
    if missing:
        raise ValueError(f"prices is missing required columns: {sorted(missing)}")
    df = normalize_datetime64ns_column(prices, "trade_date")
    df["ret_adj"] = _numeric(df["ret_adj"])
    market = (
        df.dropna(subset=["ret_adj"])
        .groupby("trade_date", as_index=False)
        .agg(market_return=("ret_adj", "mean"), n_names=("security_id", "nunique"))
        .sort_values("trade_date")
        .rename(columns={"trade_date": "date"})
        .reset_index(drop=True)
    )
    if market.empty:
        raise ValueError("no non-null returns available to build market proxy")
    market["market_return"] = _numeric(market["market_return"]).fillna(0.0)
    market["market_wealth"] = (1.0 + market["market_return"]).cumprod()
    # Drawdown through t-1 only.
    prior_wealth = market["market_wealth"].shift(1)
    prior_peak = prior_wealth.cummax()
    market["market_drawdown"] = prior_wealth / prior_peak - 1.0
    market["market_drawdown"] = market["market_drawdown"].fillna(0.0)
    prior_returns = market["market_return"].shift(1)
    market["realized_vol_21d"] = prior_returns.rolling(21, min_periods=10).std() * math.sqrt(TRADING_DAYS_PER_YEAR)
    market["realized_vol_63d"] = prior_returns.rolling(63, min_periods=21).std() * math.sqrt(TRADING_DAYS_PER_YEAR)
    market["market_return_21d_prior"] = prior_returns.rolling(21, min_periods=10).sum()
    market = normalize_datetime64ns_column(market, "date")
    return market


def attach_macro_features(market_features: pd.DataFrame, macro: pd.DataFrame | None) -> pd.DataFrame:
    """Attach release-date-aware FRED macro diagnostics to market features.

    Macro rows are merged by ``release_date`` with ``direction='backward'`` so a
    feature on date t only sees macro observations released on or before t.
    """
    out = normalize_datetime64ns_column(market_features, "date").sort_values("date")
    if macro is None or macro.empty:
        for col in ["vix", "credit_spread", "term_spread"]:
            out[col] = np.nan
        return out

    df = macro.copy()
    required = {"series_id", "release_date", "value"}
    if not required.issubset(df.columns):
        for col in ["vix", "credit_spread", "term_spread"]:
            out[col] = np.nan
        return out
    df = normalize_datetime64ns_column(df, "release_date")
    df["series_id"] = df["series_id"].astype(str).str.upper()
    df["value"] = _numeric(df["value"])
    wide = (
        df.sort_values(["release_date", "series_id"])
        .drop_duplicates(["release_date", "series_id"], keep="last")
        .pivot(index="release_date", columns="series_id", values="value")
        .sort_index()
        .reset_index()
    )
    if wide.empty:
        for col in ["vix", "credit_spread", "term_spread"]:
            out[col] = np.nan
        return out

    # Macro yields are stored as percentage points in FRED.  We only use them as
    # state indicators, so no unit conversion is required.
    if "DGS10" in wide and "DGS3MO" in wide:
        wide["term_spread"] = wide["DGS10"] - wide["DGS3MO"]
    else:
        wide["term_spread"] = np.nan
    wide["vix"] = wide["VIXCLS"] if "VIXCLS" in wide else np.nan
    wide["credit_spread"] = wide["BAA10Y"] if "BAA10Y" in wide else np.nan
    wide = normalize_datetime64ns_column(wide[["release_date", "vix", "credit_spread", "term_spread"]], "release_date").sort_values("release_date")
    merged = pd.merge_asof(out.sort_values("date"), wide, left_on="date", right_on="release_date", direction="backward")
    merged = merged.drop(columns=["release_date"], errors="ignore")
    return merged


def classify_rule_based_regimes(features: pd.DataFrame, config: RegimeRuleConfig | None = None) -> pd.DataFrame:
    """Classify daily normal/elevated/stress states from prior-only features."""
    cfg = config or RegimeRuleConfig()
    out = normalize_datetime64ns_column(features, "date").sort_values("date").reset_index(drop=True)

    out["vol_21d_threshold_stress"] = _expanding_quantile_prior(out.get("realized_vol_21d", pd.Series(index=out.index)), cfg.stress_vol_quantile, cfg.min_history_days)
    out["vol_63d_threshold_stress"] = _expanding_quantile_prior(out.get("realized_vol_63d", pd.Series(index=out.index)), cfg.stress_vol_quantile, cfg.min_history_days)
    out["vol_21d_threshold_elevated"] = _expanding_quantile_prior(out.get("realized_vol_21d", pd.Series(index=out.index)), cfg.elevated_vol_quantile, cfg.min_history_days)
    out["vol_63d_threshold_elevated"] = _expanding_quantile_prior(out.get("realized_vol_63d", pd.Series(index=out.index)), cfg.elevated_vol_quantile, cfg.min_history_days)

    stress_flags: list[pd.Series] = []
    elevated_flags: list[pd.Series] = []
    if cfg.realized_vol_21d_enabled and "realized_vol_21d" in out:
        stress_flags.append(_numeric(out["realized_vol_21d"]) >= _numeric(out["vol_21d_threshold_stress"]))
        elevated_flags.append(_numeric(out["realized_vol_21d"]) >= _numeric(out["vol_21d_threshold_elevated"]))
    if cfg.realized_vol_63d_enabled and "realized_vol_63d" in out:
        stress_flags.append(_numeric(out["realized_vol_63d"]) >= _numeric(out["vol_63d_threshold_stress"]))
        elevated_flags.append(_numeric(out["realized_vol_63d"]) >= _numeric(out["vol_63d_threshold_elevated"]))
    if cfg.market_drawdown_enabled and "market_drawdown" in out:
        dd = _numeric(out["market_drawdown"])
        stress_flags.append(dd <= cfg.stress_drawdown_threshold)
        elevated_flags.append(dd <= cfg.elevated_drawdown_threshold)
    if cfg.vix_proxy_enabled and "vix" in out:
        out["vix_threshold_stress"] = _expanding_quantile_prior(out["vix"], cfg.stress_vix_quantile, cfg.min_history_days)
        stress_flags.append(_numeric(out["vix"]) >= _numeric(out["vix_threshold_stress"]))
    else:
        out["vix_threshold_stress"] = np.nan
    if cfg.credit_spread_enabled and "credit_spread" in out:
        out["credit_threshold_stress"] = _expanding_quantile_prior(out["credit_spread"], cfg.stress_credit_quantile, cfg.min_history_days)
        stress_flags.append(_numeric(out["credit_spread"]) >= _numeric(out["credit_threshold_stress"]))
    else:
        out["credit_threshold_stress"] = np.nan
    if cfg.term_spread_enabled and "term_spread" in out:
        stress_flags.append(_numeric(out["term_spread"]) <= cfg.stress_term_spread_threshold)

    if stress_flags:
        stress_matrix = pd.concat([s.fillna(False).astype(bool) for s in stress_flags], axis=1)
        elevated_matrix = pd.concat([s.fillna(False).astype(bool) for s in elevated_flags], axis=1) if elevated_flags else pd.DataFrame(False, index=out.index, columns=[0])
        out["stress_score"] = stress_matrix.sum(axis=1).astype(int)
        out["elevated_score"] = elevated_matrix.sum(axis=1).astype(int)
    else:
        out["stress_score"] = 0
        out["elevated_score"] = 0

    drawdown = _numeric(out.get("market_drawdown", pd.Series(0.0, index=out.index))).fillna(0.0)
    rebound = _numeric(out.get("market_return_21d_prior", pd.Series(0.0, index=out.index))).fillna(0.0)
    out["momentum_crash_filter_active"] = (drawdown <= cfg.momentum_crash_drawdown_threshold) & (
        rebound >= cfg.momentum_crash_rebound_21d_threshold
    )

    state = np.where(out["stress_score"] >= 2, "stress", np.where(out["stress_score"] == 1, "elevated_risk", "normal"))
    # Momentum-crash risk is a sub-state used only for momentum strategies.
    state = np.where(out["momentum_crash_filter_active"], "momentum_crash_risk", state)
    out["regime_state"] = state
    return out


def summarize_regime_states(regime_timeline: pd.DataFrame) -> pd.DataFrame:
    """Return state counts and average feature levels for reporting."""
    if regime_timeline.empty:
        return pd.DataFrame()
    cols = [c for c in ["realized_vol_21d", "realized_vol_63d", "market_drawdown", "vix", "credit_spread", "term_spread"] if c in regime_timeline.columns]
    aggs = {c: "mean" for c in cols}
    aggs.update({"date": "count"})
    summary = regime_timeline.groupby("regime_state", as_index=False).agg(aggs).rename(columns={"date": "n_days"})
    total = float(summary["n_days"].sum()) if not summary.empty else 0.0
    summary["pct_days"] = summary["n_days"] / total if total > 0 else np.nan
    return summary
