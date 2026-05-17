"""Week 5 transaction-cost and capacity analytics.

This module consumes Week 4 baseline backtest artifacts and upgrades reporting
from ``gross / linear-net`` to ``gross / linear-net / spread-net / impact-net /
capacity-adjusted``.  Public MVP spread estimates are proxy-based because we do
not yet have quoted bid/ask data.  The market impact tier is a transparent
square-root proxy based on rolling ADV and realized volatility.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.backtest.metrics import compute_performance_metrics, cumulative_returns
from src.execution.capacity import capacity_curve_from_observed_costs, summarize_capacity
from src.execution.transaction_costs import infer_half_spread_bps, square_root_impact_cost_from_notional

TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class Week5CostCapacityConfig:
    """Config values for Week 5 cost and capacity reporting."""

    initial_aum: float = 10_000_000.0
    linear_cost_bps: float = 5.0
    high_dollar_volume_threshold: float = 1_000_000_000.0
    medium_dollar_volume_threshold: float = 100_000_000.0
    high_half_spread_bps: float = 3.0
    medium_half_spread_bps: float = 8.0
    low_half_spread_bps: float = 15.0
    impact_coefficient: float = 0.10
    volatility_lookback_days: int = 21
    adv_lookback_days: int = 21
    default_daily_volatility: float = 0.02
    volatility_floor: float = 0.0025
    adv_participation_cap: float = 0.05
    fee_bps_annual: float = 0.0
    buffer_bps_annual: float = 25.0
    practical_alpha_threshold_bps: float = 100.0
    capacity_adjusted_aum: float = 100_000_000.0
    aum_grid: tuple[float, ...] = (
        1_000_000.0,
        5_000_000.0,
        10_000_000.0,
        25_000_000.0,
        50_000_000.0,
        100_000_000.0,
        250_000_000.0,
        500_000_000.0,
        1_000_000_000.0,
    )


def estimate_half_spread_bps(adv_dollars: pd.Series, config: Week5CostCapacityConfig) -> pd.Series:
    """Assign half-spread bps by rolling ADV dollar tier.

    This wrapper keeps the Week 5 cost pipeline testable while delegating the
    actual tier logic to ``src.execution.transaction_costs``.
    """
    return infer_half_spread_bps(
        adv_dollars,
        high_threshold=config.high_dollar_volume_threshold,
        medium_threshold=config.medium_dollar_volume_threshold,
        high_bps=config.high_half_spread_bps,
        medium_bps=config.medium_half_spread_bps,
        low_bps=config.low_half_spread_bps,
    )


def load_execution_config(path: str | Path) -> Week5CostCapacityConfig:
    """Load Week 5 execution config from YAML."""
    with Path(path).open("r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}

    linear = cfg.get("cost_tiers", {}).get("linear", {})
    spread = cfg.get("cost_tiers", {}).get("spread_proxy", {})
    spread_tiers = spread.get("liquidity_tiers", {})
    impact = cfg.get("cost_tiers", {}).get("square_root_impact", {})
    capacity = cfg.get("capacity", {})
    limits = cfg.get("limits", {})

    default = Week5CostCapacityConfig()
    return Week5CostCapacityConfig(
        initial_aum=float(capacity.get("reference_aum", cfg.get("initial_aum", default.initial_aum))),
        linear_cost_bps=float(linear.get("default_cost_bps", default.linear_cost_bps)),
        high_dollar_volume_threshold=float(
            spread_tiers.get("high_dollar_volume_threshold", default.high_dollar_volume_threshold)
        ),
        medium_dollar_volume_threshold=float(
            spread_tiers.get("medium_dollar_volume_threshold", default.medium_dollar_volume_threshold)
        ),
        high_half_spread_bps=float(spread_tiers.get("high_dollar_volume_bps", default.high_half_spread_bps)),
        medium_half_spread_bps=float(
            spread_tiers.get("medium_dollar_volume_bps", default.medium_half_spread_bps)
        ),
        low_half_spread_bps=float(spread_tiers.get("low_dollar_volume_bps", default.low_half_spread_bps)),
        impact_coefficient=float(impact.get("impact_coefficient", default.impact_coefficient)),
        volatility_lookback_days=int(impact.get("volatility_lookback_days", default.volatility_lookback_days)),
        adv_lookback_days=int(impact.get("adv_lookback_days", default.adv_lookback_days)),
        default_daily_volatility=float(impact.get("default_daily_volatility", default.default_daily_volatility)),
        volatility_floor=float(impact.get("volatility_floor", default.volatility_floor)),
        adv_participation_cap=float(limits.get("adv_participation_cap", default.adv_participation_cap)),
        fee_bps_annual=float(capacity.get("fee_bps_annual", default.fee_bps_annual)),
        buffer_bps_annual=float(capacity.get("buffer_bps_annual", default.buffer_bps_annual)),
        practical_alpha_threshold_bps=float(
            capacity.get("practical_alpha_threshold_bps", default.practical_alpha_threshold_bps)
        ),
        capacity_adjusted_aum=float(capacity.get("capacity_adjusted_aum", default.capacity_adjusted_aum)),
        aum_grid=tuple(float(x) for x in capacity.get("aum_grid", default.aum_grid)),
    )


def _read_required_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Required Week 4 artifact not found: {path}")
    return pd.read_csv(path)


def _strategy_from_run_id(run_id: str) -> str:
    return str(run_id).replace("week4_", "").replace("week5_", "")


def _week5_run_id(run_id: str) -> str:
    return "week5_" + _strategy_from_run_id(run_id)


def read_week4_artifacts(backtest_dir: str | Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read Week 4 daily returns, trades, metrics, and constraint diagnostics."""
    root = Path(backtest_dir)
    daily = _read_required_csv(root / "baseline_daily_returns.csv")
    trades = _read_required_csv(root / "baseline_trades.csv")
    metrics = _read_required_csv(root / "baseline_metrics.csv")
    diagnostics = _read_required_csv(root / "baseline_constraint_diagnostics.csv")

    if daily.empty:
        raise ValueError("baseline_daily_returns.csv is empty; run Week 4 first")
    if trades.empty:
        raise ValueError("baseline_trades.csv is empty; run Week 4 first")

    daily["date"] = pd.to_datetime(daily["date"])
    trades["trade_date"] = pd.to_datetime(trades["trade_date"]).astype("datetime64[ns]")
    if "strategy" not in daily.columns:
        daily["strategy"] = daily["run_id"].map(_strategy_from_run_id)
    if "strategy" not in trades.columns:
        trades["strategy"] = trades["run_id"].map(_strategy_from_run_id)
    daily["base_run_id"] = daily["run_id"].astype(str)
    trades["base_run_id"] = trades["run_id"].astype(str)
    daily["run_id"] = daily["base_run_id"].map(_week5_run_id)
    trades["run_id"] = trades["base_run_id"].map(_week5_run_id)
    return daily, trades, metrics, diagnostics


def read_price_features(db_path: str | Path, config: Week5CostCapacityConfig) -> pd.DataFrame:
    """Read daily prices and compute as-of ADV, volatility, and spread proxies.

    Rolling inputs are shifted by one day.  A trade-cost estimate at rebalance
    date t therefore uses information available before the estimate, not future
    volume or future returns.
    """
    con = duckdb.connect(str(db_path))
    try:
        prices = con.execute(
            """
            SELECT security_id, trade_date, adj_close, volume, ret_adj, dollar_volume
            FROM prices_daily
            ORDER BY security_id, trade_date
            """
        ).fetchdf()
    finally:
        con.close()

    if prices.empty:
        raise ValueError("prices_daily is empty; run Week 2 data pipeline first")

    prices["security_id"] = prices["security_id"].astype(str)
    prices["trade_date"] = pd.to_datetime(prices["trade_date"]).astype("datetime64[ns]")
    for col in ["adj_close", "volume", "ret_adj", "dollar_volume"]:
        prices[col] = pd.to_numeric(prices[col], errors="coerce")
    prices["dollar_volume"] = prices["dollar_volume"].fillna(prices["adj_close"] * prices["volume"])

    parts: list[pd.DataFrame] = []
    for _, group in prices.groupby("security_id", sort=False):
        g = group.sort_values("trade_date").copy()
        g["adv_dollars"] = g["dollar_volume"].shift(1).rolling(config.adv_lookback_days, min_periods=5).mean()
        g["adv_shares"] = g["volume"].shift(1).rolling(config.adv_lookback_days, min_periods=5).mean()
        g["realized_vol"] = g["ret_adj"].shift(1).rolling(config.volatility_lookback_days, min_periods=5).std()
        parts.append(g)
    features = pd.concat(parts, ignore_index=True)

    features["adv_dollars"] = features["adv_dollars"].fillna(features["dollar_volume"])
    features["adv_shares"] = features["adv_shares"].fillna(features["volume"])
    features["realized_vol"] = features["realized_vol"].fillna(config.default_daily_volatility)
    features["realized_vol"] = features["realized_vol"].clip(lower=config.volatility_floor)
    features["half_spread_bps"] = infer_half_spread_bps(
        features["adv_dollars"],
        high_threshold=config.high_dollar_volume_threshold,
        medium_threshold=config.medium_dollar_volume_threshold,
        high_bps=config.high_half_spread_bps,
        medium_bps=config.medium_half_spread_bps,
        low_bps=config.low_half_spread_bps,
    )
    return features[
        [
            "security_id",
            "trade_date",
            "adj_close",
            "volume",
            "dollar_volume",
            "adv_dollars",
            "adv_shares",
            "realized_vol",
            "half_spread_bps",
        ]
    ]


def _merge_trade_features(trades: pd.DataFrame, features: pd.DataFrame) -> pd.DataFrame:
    """As-of merge trade rows to most recent available price/liquidity features."""
    out_parts: list[pd.DataFrame] = []
    trades = trades.copy()
    trades["security_id"] = trades["security_id"].astype(str)
    trades["trade_date"] = pd.to_datetime(trades["trade_date"]).astype("datetime64[ns]")
    features = features.copy()
    features["security_id"] = features["security_id"].astype(str)
    features["trade_date"] = pd.to_datetime(features["trade_date"]).astype("datetime64[ns]")

    feature_cols = [c for c in features.columns if c != "security_id"]
    for security_id, tgroup in trades.groupby("security_id", sort=False):
        fgroup = features.loc[features["security_id"] == security_id].sort_values("trade_date")
        tgroup = tgroup.sort_values("trade_date")
        if fgroup.empty:
            merged = tgroup.copy()
            for col in feature_cols:
                if col != "trade_date":
                    merged[col] = np.nan
        else:
            merged = pd.merge_asof(tgroup, fgroup.drop(columns=["security_id"]), on="trade_date", direction="backward")
        out_parts.append(merged)
    return pd.concat(out_parts, ignore_index=True) if out_parts else pd.DataFrame()


def estimate_trade_costs(
    trades: pd.DataFrame,
    price_features: pd.DataFrame,
    config: Week5CostCapacityConfig,
) -> pd.DataFrame:
    """Estimate linear, spread, impact cost and ADV participation per trade."""
    merged = _merge_trade_features(trades, price_features)
    if merged.empty:
        return pd.DataFrame()

    out = merged.copy()
    out["notional_abs"] = pd.to_numeric(out["notional_traded"], errors="coerce").abs().fillna(0.0)
    shares = pd.to_numeric(out.get("shares_traded", pd.Series(index=out.index)), errors="coerce").abs()
    price = pd.to_numeric(out.get("adj_close", pd.Series(index=out.index)), errors="coerce")
    missing_shares = shares.isna() | (shares <= 0)
    shares = shares.where(~missing_shares, out["notional_abs"] / price.replace(0.0, np.nan))
    out["shares_abs"] = shares.fillna(0.0)

    adv_dollars = pd.to_numeric(out.get("adv_dollars", pd.Series(index=out.index)), errors="coerce")
    adv_shares = pd.to_numeric(out.get("adv_shares", pd.Series(index=out.index)), errors="coerce")
    participation_dollars = out["notional_abs"] / adv_dollars.replace(0.0, np.nan)
    participation_shares = out["shares_abs"] / adv_shares.replace(0.0, np.nan)
    out["participation_rate"] = participation_shares.fillna(participation_dollars).replace(
        [np.inf, -np.inf], np.nan
    )

    half_spread = pd.to_numeric(out.get("half_spread_bps", pd.Series(index=out.index)), errors="coerce").fillna(
        config.medium_half_spread_bps
    )
    out["estimated_linear_cost"] = out["notional_abs"] * config.linear_cost_bps / 10_000.0
    out["estimated_spread_cost"] = out["notional_abs"] * half_spread / 10_000.0
    out["estimated_impact_cost"] = square_root_impact_cost_from_notional(
        out["notional_abs"],
        adv_dollars,
        out.get("realized_vol", pd.Series(index=out.index)),
        impact_coefficient=config.impact_coefficient,
        volatility_floor=config.volatility_floor,
    )
    out["adv_participation_cap"] = config.adv_participation_cap
    out["adv_cap_breach"] = out["participation_rate"] > config.adv_participation_cap
    out["liquidity_source"] = "rolling_adv_proxy"
    return out


def aggregate_trade_costs(trade_costs: pd.DataFrame, config: Week5CostCapacityConfig) -> pd.DataFrame:
    """Aggregate estimated trade costs by run and rebalance date."""
    if trade_costs.empty:
        return pd.DataFrame()
    grouped = trade_costs.groupby(["run_id", "base_run_id", "strategy", "trade_date"], as_index=False).agg(
        linear_cost_dollars=("estimated_linear_cost", "sum"),
        spread_cost_dollars=("estimated_spread_cost", "sum"),
        impact_cost_dollars=("estimated_impact_cost", "sum"),
        participation_rate_max=("participation_rate", "max"),
        participation_rate_p95=(
            "participation_rate",
            lambda x: float(np.nanpercentile(x, 95)) if x.notna().any() else np.nan,
        ),
        adv_cap_breach_count=("adv_cap_breach", "sum"),
        n_trades=("security_id", "count"),
    )
    grouped["linear_cost_return"] = grouped["linear_cost_dollars"] / config.initial_aum
    grouped["spread_cost_return"] = grouped["spread_cost_dollars"] / config.initial_aum
    grouped["impact_cost_return"] = grouped["impact_cost_dollars"] / config.initial_aum
    return grouped


def apply_costs_to_daily_returns(
    daily: pd.DataFrame,
    aggregated_costs: pd.DataFrame,
    config: Week5CostCapacityConfig,
) -> pd.DataFrame:
    """Attach execution costs and build net-return columns.

    Costs are applied to the first daily PnL row strictly after the trade date,
    matching the Week 4 anti-leakage convention.
    """
    out = daily.copy()
    out["date"] = pd.to_datetime(out["date"])
    out = out.sort_values(["run_id", "date"]).reset_index(drop=True)

    if "gross_return" not in out.columns:
        raise ValueError("baseline_daily_returns.csv must contain gross_return")
    out["gross_return"] = pd.to_numeric(out["gross_return"], errors="coerce").fillna(0.0)
    if "linear_cost_return" in out.columns:
        out["linear_cost_return"] = pd.to_numeric(out["linear_cost_return"], errors="coerce").fillna(0.0)
    else:
        out["linear_cost_return"] = 0.0
    out["spread_cost_return"] = 0.0
    out["impact_cost_return"] = 0.0
    out["participation_rate_max"] = 0.0
    out["adv_cap_breach_count"] = 0.0

    if not aggregated_costs.empty:
        costs = aggregated_costs.copy()
        costs["trade_date"] = pd.to_datetime(costs["trade_date"])
        for run_id, cgroup in costs.groupby("run_id", sort=False):
            mask = out["run_id"] == run_id
            dates = out.loc[mask, "date"]
            if dates.empty:
                continue
            run_index = dates.index.to_numpy()
            run_dates = dates.to_numpy(dtype="datetime64[ns]")
            for _, cost_row in cgroup.iterrows():
                next_positions = np.flatnonzero(run_dates > np.datetime64(cost_row["trade_date"]))
                if len(next_positions) == 0:
                    continue
                idx = run_index[int(next_positions[0])]
                out.loc[idx, "spread_cost_return"] += float(cost_row.get("spread_cost_return", 0.0) or 0.0)
                out.loc[idx, "impact_cost_return"] += float(cost_row.get("impact_cost_return", 0.0) or 0.0)
                out.loc[idx, "participation_rate_max"] = max(
                    float(out.loc[idx, "participation_rate_max"]),
                    float(cost_row.get("participation_rate_max", 0.0) or 0.0),
                )
                out.loc[idx, "adv_cap_breach_count"] += float(cost_row.get("adv_cap_breach_count", 0.0) or 0.0)

    out["linear_net_return"] = out["gross_return"] - out["linear_cost_return"]
    out["spread_net_return"] = out["linear_net_return"] - out["spread_cost_return"]
    out["impact_net_return"] = out["spread_net_return"] - out["impact_cost_return"]

    impact_scale = np.sqrt(config.capacity_adjusted_aum / config.initial_aum)
    annual_drag = (config.fee_bps_annual + config.buffer_bps_annual) / 10_000.0 / TRADING_DAYS_PER_YEAR
    out["capacity_adjusted_return"] = (
        out["gross_return"]
        - out["linear_cost_return"]
        - out["spread_cost_return"]
        - out["impact_cost_return"] * impact_scale
        - annual_drag
    )
    out["capacity_adjusted_aum"] = config.capacity_adjusted_aum
    return out


def compute_cost_tier_metrics(daily_costed: pd.DataFrame, diagnostics: pd.DataFrame | None = None) -> pd.DataFrame:
    """Compute performance metrics for every Week 5 cost tier."""
    tier_cols = {
        "gross": "gross_return",
        "linear_net": "linear_net_return",
        "spread_net": "spread_net_return",
        "impact_net": "impact_net_return",
        "capacity_adjusted": "capacity_adjusted_return",
    }
    turnover_by_strategy: dict[str, pd.Series] = {}
    if diagnostics is not None and not diagnostics.empty and {"strategy", "turnover"}.issubset(diagnostics.columns):
        for strategy, group in diagnostics.groupby("strategy"):
            turnover_by_strategy[strategy] = pd.to_numeric(group["turnover"], errors="coerce")

    rows: list[dict[str, Any]] = []
    for (run_id, strategy), group in daily_costed.groupby(["run_id", "strategy"], sort=True):
        ordered = group.sort_values("date")
        turnover = turnover_by_strategy.get(strategy)
        for tier, col in tier_cols.items():
            row = compute_performance_metrics(ordered[col], turnover=turnover)
            row.update({"run_id": run_id, "strategy": strategy, "cost_tier": tier})
            rows.append(row)
    return pd.DataFrame(rows)


def build_cumulative_wealth(daily_costed: pd.DataFrame) -> pd.DataFrame:
    """Create dashboard-ready cumulative wealth by strategy and cost tier."""
    tier_cols = {
        "gross": "gross_return",
        "linear_net": "linear_net_return",
        "spread_net": "spread_net_return",
        "impact_net": "impact_net_return",
        "capacity_adjusted": "capacity_adjusted_return",
    }
    rows: list[pd.DataFrame] = []
    for (run_id, strategy), group in daily_costed.groupby(["run_id", "strategy"], sort=True):
        ordered = group.sort_values("date")
        for tier, col in tier_cols.items():
            wealth = cumulative_returns(ordered[col])
            rows.append(
                pd.DataFrame(
                    {
                        "date": ordered["date"].to_numpy(),
                        "run_id": run_id,
                        "strategy": strategy,
                        "cost_tier": tier,
                        "wealth": wealth.to_numpy(),
                    }
                )
            )
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def summarize_cost_drag(daily_costed: pd.DataFrame, config: Week5CostCapacityConfig) -> pd.DataFrame:
    """Annualize cost drag by source in basis points."""
    rows: list[dict[str, Any]] = []
    source_cols = {
        "linear": "linear_cost_return",
        "spread": "spread_cost_return",
        "impact": "impact_cost_return",
    }
    for (run_id, strategy), group in daily_costed.groupby(["run_id", "strategy"], sort=True):
        years = max(len(group) / TRADING_DAYS_PER_YEAR, 1e-12)
        for source, col in source_cols.items():
            rows.append(
                {
                    "run_id": run_id,
                    "strategy": strategy,
                    "cost_source": source,
                    "total_cost_return": float(group[col].sum()),
                    "annualized_cost_bps": float(group[col].sum() / years * 10_000.0),
                }
            )
        rows.append(
            {
                "run_id": run_id,
                "strategy": strategy,
                "cost_source": "fee_plus_buffer",
                "total_cost_return": float((config.fee_bps_annual + config.buffer_bps_annual) / 10_000.0 * years),
                "annualized_cost_bps": float(config.fee_bps_annual + config.buffer_bps_annual),
            }
        )
    return pd.DataFrame(rows)


def summarize_turnover_and_adv(diagnostics: pd.DataFrame, trade_costs: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Create turnover decomposition and ADV usage tables."""
    turnover = pd.DataFrame()
    if diagnostics is not None and not diagnostics.empty:
        turnover = diagnostics.groupby("strategy", as_index=False).agg(
            avg_one_way_turnover=("turnover", "mean"),
            max_one_way_turnover=("turnover", "max"),
            n_rebalances=("turnover", "count"),
            avg_names=("n_names", "mean"),
            min_names=("n_names", "min"),
        )

    adv_usage = pd.DataFrame()
    if trade_costs is not None and not trade_costs.empty:
        adv_usage = trade_costs.groupby(["run_id", "strategy"], as_index=False).agg(
            n_trades=("security_id", "count"),
            participation_mean=("participation_rate", "mean"),
            participation_p95=(
                "participation_rate",
                lambda x: float(np.nanpercentile(x, 95)) if x.notna().any() else np.nan,
            ),
            participation_max=("participation_rate", "max"),
            adv_cap_breach_count=("adv_cap_breach", "sum"),
            total_notional=("notional_abs", "sum"),
        )
    return turnover, adv_usage


def build_capacity_curve(
    cost_metrics: pd.DataFrame,
    cost_drag: pd.DataFrame,
    config: Week5CostCapacityConfig,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build strategy-level capacity curves using square-root impact scaling."""
    rows: list[pd.DataFrame] = []
    summaries: list[dict[str, Any]] = []
    if cost_metrics.empty:
        return pd.DataFrame(), pd.DataFrame()

    gross = cost_metrics[cost_metrics["cost_tier"] == "gross"].set_index("strategy")
    drag = cost_drag.pivot_table(
        index="strategy",
        columns="cost_source",
        values="annualized_cost_bps",
        aggfunc="sum",
        fill_value=0.0,
    )
    for strategy, gross_row in gross.iterrows():
        gross_bps = float(gross_row["annualized_return"] * 10_000.0)
        linear_bps = float(drag.get("linear", pd.Series(dtype=float)).get(strategy, 0.0))
        spread_bps = float(drag.get("spread", pd.Series(dtype=float)).get(strategy, 0.0))
        impact_bps = float(drag.get("impact", pd.Series(dtype=float)).get(strategy, 0.0))
        curve = capacity_curve_from_observed_costs(
            aum_grid=config.aum_grid,
            reference_aum=config.initial_aum,
            gross_alpha_bps=gross_bps,
            linear_bps=linear_bps,
            spread_bps=spread_bps,
            impact_bps_at_reference_aum=impact_bps,
            fee_bps=config.fee_bps_annual,
            buffer_bps=config.buffer_bps_annual,
        )
        curve.insert(0, "strategy", strategy)
        rows.append(curve)
        summary = summarize_capacity(curve, threshold_bps=config.practical_alpha_threshold_bps)
        initial_match = curve.loc[curve["aum"] == config.initial_aum, "net_alpha_bps"]
        summaries.append(
            {
                "strategy": strategy,
                **summary,
                "net_alpha_bps_at_initial_aum": float(initial_match.iloc[0]) if not initial_match.empty else np.nan,
            }
        )
    return (pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(), pd.DataFrame(summaries))


def persist_week5_execution_costs(db_path: str | Path, trade_costs: pd.DataFrame) -> None:
    """Insert Week 5 execution-cost rows without overwriting Week 4 rows."""
    if trade_costs.empty:
        return
    raw = trade_costs.copy()
    raw["trade_date"] = pd.to_datetime(raw["trade_date"]).dt.date
    con = duckdb.connect(str(db_path))
    try:
        con.execute("DELETE FROM executions WHERE run_id LIKE 'week5_%'")
        con.register("_week5_exec_raw", raw)
        con.execute(
            """
            INSERT INTO executions
            SELECT run_id,
                   trade_date,
                   security_id,
                   shares_traded,
                   notional_traded,
                   estimated_linear_cost,
                   estimated_spread_cost,
                   estimated_impact_cost,
                   participation_rate
            FROM _week5_exec_raw
            """
        )
    finally:
        con.close()


@dataclass(frozen=True)
class Week5CostCapacityResult:
    """Output paths and row counts from Week 5."""

    output_dir: Path
    costed_daily_rows: int
    cost_metric_rows: int
    trade_cost_rows: int
    capacity_rows: int
    capacity_summary_rows: int
    adv_breach_count: int


def run_cost_capacity_pipeline(
    db_path: str | Path,
    execution_config_path: str | Path,
    backtest_dir: str | Path,
    output_dir: str | Path,
    persist: bool = True,
    run_id_prefix: str = "week4",
) -> Week5CostCapacityResult:
    """Run the full Week 5 costs/capacity pipeline."""
    config = load_execution_config(execution_config_path)
    daily, trades, _baseline_metrics, diagnostics = read_week4_artifacts(backtest_dir)
    features = read_price_features(db_path, config)
    trade_costs = estimate_trade_costs(trades, features, config)
    aggregated_costs = aggregate_trade_costs(trade_costs, config)
    costed_daily = apply_costs_to_daily_returns(daily, aggregated_costs, config)
    cost_metrics = compute_cost_tier_metrics(costed_daily, diagnostics)
    wealth = build_cumulative_wealth(costed_daily)
    cost_drag = summarize_cost_drag(costed_daily, config)
    turnover, adv_usage = summarize_turnover_and_adv(diagnostics, trade_costs)
    capacity_curve, capacity_summary = build_capacity_curve(cost_metrics, cost_drag, config)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    costed_daily.to_csv(out / "baseline_daily_returns_costed.csv", index=False)
    cost_metrics.to_csv(out / "baseline_metrics_cost_tiers.csv", index=False)
    wealth.to_csv(out / "baseline_cumulative_wealth_cost_tiers.csv", index=False)
    trade_costs.to_csv(out / "trade_cost_estimates.csv", index=False)
    aggregated_costs.to_csv(out / "rebalance_cost_summary.csv", index=False)
    cost_drag.to_csv(out / "cost_drag_by_source.csv", index=False)
    turnover.to_csv(out / "turnover_decomposition.csv", index=False)
    adv_usage.to_csv(out / "adv_usage.csv", index=False)
    capacity_curve.to_csv(out / "capacity_curve.csv", index=False)
    capacity_summary.to_csv(out / "capacity_summary.csv", index=False)

    if persist:
        persist_week5_execution_costs(db_path, trade_costs)

    adv_breach_count = int(trade_costs.get("adv_cap_breach", pd.Series(dtype=bool)).sum()) if not trade_costs.empty else 0
    return Week5CostCapacityResult(
        output_dir=out,
        costed_daily_rows=len(costed_daily),
        cost_metric_rows=len(cost_metrics),
        trade_cost_rows=len(trade_costs),
        capacity_rows=len(capacity_curve),
        capacity_summary_rows=len(capacity_summary),
        adv_breach_count=adv_breach_count,
    )
