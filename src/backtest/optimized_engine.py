"""Week 6 optimized portfolio backtest engine.

Runs constrained MVO portfolios over the existing Week 2/3 data and writes
optimizer diagnostics. The output is intentionally separated from Week 4 baseline
outputs so that optimizer performance is not confused with the pre-registered
rank-weight baselines.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src.backtest.metrics import compute_performance_metrics, cumulative_returns, max_drawdown
from src.portfolio.optimizer_mvo import MVOConfig, optimizer_acceptance_summary, parse_mvo_config, solve_constrained_mvo


@dataclass(frozen=True)
class OptimizedStrategySpec:
    name: str
    signal: str


@dataclass(frozen=True)
class OptimizedBacktestConfig:
    run_id_prefix: str = "week6"
    starting_value: float = 10_000_000.0
    linear_cost_bps: float = 5.0
    covariance_lookback_days: int = 252
    min_covariance_obs: int = 126
    min_solver_success_rate: float = 0.95


@dataclass
class OptimizedBacktestResult:
    daily_returns: pd.DataFrame
    metrics: pd.DataFrame
    weights: pd.DataFrame
    trades: pd.DataFrame
    risk_snapshots: pd.DataFrame
    optimizer_diagnostics: pd.DataFrame
    acceptance_summary: pd.DataFrame


def strategy_specs_from_optimizer_config(raw: dict) -> list[OptimizedStrategySpec]:
    """Parse Week 6 strategy definitions from optimizer config."""
    items = raw.get("week6", {}).get("strategies") or raw.get("optimizer_strategies") or []
    specs: list[OptimizedStrategySpec] = []
    for item in items:
        if not isinstance(item, dict):
            raise TypeError("optimizer strategy entries must be dictionaries")
        specs.append(OptimizedStrategySpec(name=str(item["name"]), signal=str(item["signal"])))
    if not specs:
        specs = [
            OptimizedStrategySpec("mvo_composite_long_only", "composite_score"),
            OptimizedStrategySpec("mvo_momentum_long_only", "momentum_z"),
            OptimizedStrategySpec("mvo_lowvol_long_only", "lowvol_z"),
        ]
    return specs


def parse_backtest_config(raw: dict) -> OptimizedBacktestConfig:
    """Parse optimizer backtest runtime parameters."""
    week6 = raw.get("week6", {})
    return OptimizedBacktestConfig(
        run_id_prefix=str(week6.get("run_id_prefix", raw.get("run_id_prefix", "week6"))),
        starting_value=float(week6.get("starting_value", raw.get("starting_value", 10_000_000.0))),
        linear_cost_bps=float(week6.get("linear_cost_bps", raw.get("linear_cost_bps", 5.0))),
        covariance_lookback_days=int(week6.get("covariance_lookback_days", raw.get("covariance_lookback_days", 252))),
        min_covariance_obs=int(week6.get("min_covariance_obs", raw.get("min_covariance_obs", 126))),
        min_solver_success_rate=float(raw.get("acceptance_gate", {}).get("min_solver_success_rate", week6.get("min_solver_success_rate", 0.95))),
    )


def _read_prices(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """
        SELECT security_id, trade_date, adj_close, ret_adj, dollar_volume
        FROM prices_daily
        ORDER BY trade_date, security_id
        """
    ).fetchdf()
    if df.empty:
        raise ValueError("prices_daily is empty; run Week 2 data pipeline first")
    df["trade_date"] = pd.to_datetime(df["trade_date"])
    df["security_id"] = df["security_id"].astype(str)
    if df["ret_adj"].isna().all():
        df["ret_adj"] = df.groupby("security_id")["adj_close"].pct_change()
    return df


def _read_signals(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute("SELECT * FROM factor_signals_monthly ORDER BY signal_date, security_id").fetchdf()
    if df.empty:
        raise ValueError("factor_signals_monthly is empty; run Week 3 signal pipeline first")
    df["signal_date"] = pd.to_datetime(df["signal_date"])
    df["security_id"] = df["security_id"].astype(str)
    return df


def _read_sectors(con: duckdb.DuckDBPyConnection) -> pd.Series:
    df = con.execute(
        """
        SELECT security_id, COALESCE(gics_sector, sector, 'Unknown') AS sector
        FROM security_master
        """
    ).fetchdf()
    if df.empty:
        return pd.Series(dtype=object)
    df["security_id"] = df["security_id"].astype(str)
    return df.drop_duplicates("security_id").set_index("security_id")["sector"].astype(str)


def _wide(prices: pd.DataFrame, value_col: str) -> pd.DataFrame:
    return prices.pivot(index="trade_date", columns="security_id", values=value_col).sort_index().astype(float)


def _nearest_price_row(price_wide: pd.DataFrame, asof: pd.Timestamp) -> pd.Series:
    eligible = price_wide.index[price_wide.index <= asof]
    if len(eligible) == 0:
        return pd.Series(dtype=float)
    return price_wide.loc[eligible[-1]]


def _persist_to_duckdb(con: duckdb.DuckDBPyConnection, result: OptimizedBacktestResult, run_id_prefix: str) -> None:
    prefix = f"{run_id_prefix}_%"
    con.execute("DELETE FROM portfolio_weights WHERE run_id LIKE ?", [prefix])
    con.execute("DELETE FROM executions WHERE run_id LIKE ?", [prefix])
    con.execute("DELETE FROM risk_snapshot WHERE run_id LIKE ?", [prefix])
    if not result.weights.empty:
        con.register("_week6_weights", result.weights)
        con.execute(
            """
            INSERT INTO portfolio_weights
            SELECT run_id, rebalance_date, security_id, pretrade_weight, target_weight, posttrade_weight
            FROM _week6_weights
            """
        )
    if not result.trades.empty:
        con.register("_week6_trades", result.trades)
        con.execute(
            """
            INSERT INTO executions
            SELECT run_id, trade_date, security_id, shares_traded, notional_traded,
                   estimated_linear_cost, estimated_spread_cost, estimated_impact_cost, participation_rate
            FROM _week6_trades
            """
        )
    if not result.risk_snapshots.empty:
        con.register("_week6_risk", result.risk_snapshots)
        con.execute(
            """
            INSERT INTO risk_snapshot
            SELECT run_id, asof_date, ex_ante_vol, var_95, var_99, es_95, es_99,
                   gross_exposure, net_exposure, turnover_1m, max_drawdown, beta, tracking_error
            FROM _week6_risk
            """
        )


def _run_one_strategy(
    *,
    spec: OptimizedStrategySpec,
    signals: pd.DataFrame,
    returns: pd.DataFrame,
    prices: pd.DataFrame,
    adv_wide: pd.DataFrame,
    sectors: pd.Series,
    optimizer_config: MVOConfig,
    backtest_config: OptimizedBacktestConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    signal_dates = sorted(pd.to_datetime(signals["signal_date"].drop_duplicates()))
    previous_weights = pd.Series(dtype=float)
    run_id = f"{backtest_config.run_id_prefix}_{spec.name}"

    daily_parts: list[pd.DataFrame] = []
    weight_rows: list[dict[str, object]] = []
    trade_rows: list[dict[str, object]] = []
    risk_rows: list[dict[str, object]] = []
    diagnostic_rows: list[dict[str, object]] = []
    cumulative_gross_returns: list[float] = []

    for i, signal_date in enumerate(signal_dates):
        frame = signals.loc[signals["signal_date"] == signal_date, ["security_id", spec.signal]].dropna().copy()
        if frame.empty:
            continue
        scores = frame.set_index("security_id")[spec.signal]
        returns_window = returns.loc[returns.index <= signal_date].tail(backtest_config.covariance_lookback_days)
        if len(returns_window) < backtest_config.min_covariance_obs:
            continue
        eligible_names = [name for name in scores.index.astype(str) if name in returns_window.columns]
        if not eligible_names:
            continue
        scores = scores.reindex(eligible_names).dropna()
        returns_window = returns_window.reindex(columns=scores.index).fillna(0.0)
        adv_row = _nearest_price_row(adv_wide.reindex(columns=scores.index), signal_date)
        target_weights, diag = solve_constrained_mvo(
            signal_scores=scores,
            returns_window=returns_window,
            previous_weights=previous_weights,
            sectors=sectors.reindex(scores.index),
            rolling_adv=adv_row,
            config=optimizer_config,
        )
        if target_weights.empty:
            continue

        next_signal_date = signal_dates[i + 1] if i + 1 < len(signal_dates) else returns.index.max()
        period_dates = returns.index[(returns.index > signal_date) & (returns.index <= next_signal_date)]
        if len(period_dates) == 0:
            previous_weights = target_weights
            continue

        aligned_returns = returns.reindex(index=period_dates, columns=target_weights.index).fillna(0.0)
        gross = aligned_returns.dot(target_weights)

        all_names = previous_weights.index.union(target_weights.index)
        prev = previous_weights.reindex(all_names).fillna(0.0)
        targ = target_weights.reindex(all_names).fillna(0.0)
        delta = targ - prev
        traded_weight_abs = delta.abs()
        linear_cost_return = float(traded_weight_abs.sum() * backtest_config.linear_cost_bps / 10_000.0)
        linear_net = gross.copy()
        linear_net.iloc[0] = linear_net.iloc[0] - linear_cost_return

        daily_parts.append(
            pd.DataFrame(
                {
                    "date": period_dates,
                    "run_id": run_id,
                    "strategy": spec.name,
                    "gross_return": gross.to_numpy(dtype=float),
                    "linear_net_return": linear_net.to_numpy(dtype=float),
                    "linear_cost_return": [linear_cost_return] + [0.0] * (len(period_dates) - 1),
                }
            )
        )
        cumulative_gross_returns.extend(gross.to_list())

        price_row = _nearest_price_row(prices, signal_date)
        for security_id in all_names:
            pre_w = float(prev.get(security_id, 0.0))
            target_w = float(targ.get(security_id, 0.0))
            if abs(pre_w) > 0 or abs(target_w) > 0:
                weight_rows.append(
                    {
                        "run_id": run_id,
                        "rebalance_date": signal_date.date(),
                        "security_id": security_id,
                        "pretrade_weight": pre_w,
                        "target_weight": target_w,
                        "posttrade_weight": target_w,
                    }
                )
            trade_weight = float(delta.get(security_id, 0.0))
            if abs(trade_weight) > 1e-12:
                px = float(price_row.get(security_id, np.nan)) if not price_row.empty else np.nan
                notional_signed = trade_weight * backtest_config.starting_value
                shares = notional_signed / px if px and not np.isnan(px) and px > 0 else np.nan
                adv_value = float(adv_row.get(security_id, np.nan)) if not adv_row.empty else np.nan
                participation = abs(notional_signed) / adv_value if adv_value and not np.isnan(adv_value) and adv_value > 0 else np.nan
                trade_rows.append(
                    {
                        "run_id": run_id,
                        "trade_date": signal_date.date(),
                        "security_id": security_id,
                        "shares_traded": shares,
                        "notional_traded": abs(notional_signed),
                        "estimated_linear_cost": abs(notional_signed) * backtest_config.linear_cost_bps / 10_000.0,
                        "estimated_spread_cost": 0.0,
                        "estimated_impact_cost": 0.0,
                        "participation_rate": participation,
                    }
                )

        gross_so_far = pd.Series(cumulative_gross_returns)
        risk_rows.append(
            {
                "run_id": run_id,
                "asof_date": signal_date.date(),
                "ex_ante_vol": diag.ex_ante_vol_annualized,
                "var_95": np.nan,
                "var_99": np.nan,
                "es_95": np.nan,
                "es_99": np.nan,
                "gross_exposure": float(target_weights.abs().sum()),
                "net_exposure": float(target_weights.sum()),
                "turnover_1m": diag.turnover_one_way,
                "max_drawdown": max_drawdown(gross_so_far),
                "beta": diag.beta,
                "tracking_error": np.nan,
            }
        )
        row = diag.to_dict()
        row.update({"run_id": run_id, "strategy": spec.name, "signal": spec.signal, "rebalance_date": signal_date.date()})
        diagnostic_rows.append(row)
        previous_weights = target_weights

    daily = pd.concat(daily_parts, ignore_index=True) if daily_parts else pd.DataFrame()
    return daily, pd.DataFrame(weight_rows), pd.DataFrame(trade_rows), pd.DataFrame(risk_rows), pd.DataFrame(diagnostic_rows)


def run_optimized_backtests(
    db_path: str | Path,
    optimizer_config_raw: dict,
    output_dir: str | Path | None = None,
    persist: bool = True,
) -> OptimizedBacktestResult:
    """Run Week 6 optimized backtests and optionally persist outputs."""
    strategies = strategy_specs_from_optimizer_config(optimizer_config_raw)
    opt_cfg = parse_mvo_config(optimizer_config_raw)
    bt_cfg = parse_backtest_config(optimizer_config_raw)

    con = duckdb.connect(str(db_path))
    price_rows = _read_prices(con)
    signals = _read_signals(con)
    sectors = _read_sectors(con)
    returns = _wide(price_rows, "ret_adj")
    price_wide = _wide(price_rows, "adj_close")
    adv_wide = _wide(price_rows, "dollar_volume").rolling(21, min_periods=5).mean()

    all_daily: list[pd.DataFrame] = []
    all_weights: list[pd.DataFrame] = []
    all_trades: list[pd.DataFrame] = []
    all_risk: list[pd.DataFrame] = []
    all_diag: list[pd.DataFrame] = []
    metric_rows: list[dict[str, object]] = []

    for spec in strategies:
        daily, weights, trades, risk, diag = _run_one_strategy(
            spec=spec,
            signals=signals,
            returns=returns,
            prices=price_wide,
            adv_wide=adv_wide,
            sectors=sectors,
            optimizer_config=opt_cfg,
            backtest_config=bt_cfg,
        )
        if daily.empty:
            continue
        run_id = f"{bt_cfg.run_id_prefix}_{spec.name}"
        turnover_series = diag.set_index("rebalance_date")["turnover_one_way"] if not diag.empty else None
        for tier, series in [("gross", daily.set_index("date")["gross_return"]), ("linear_net", daily.set_index("date")["linear_net_return"])]: 
            row = compute_performance_metrics(series, turnover=turnover_series)
            row.update({"run_id": run_id, "strategy": spec.name, "cost_tier": tier})
            metric_rows.append(row)
        all_daily.append(daily)
        all_weights.append(weights)
        all_trades.append(trades)
        all_risk.append(risk)
        all_diag.append(diag)

    result = OptimizedBacktestResult(
        daily_returns=pd.concat(all_daily, ignore_index=True) if all_daily else pd.DataFrame(),
        metrics=pd.DataFrame(metric_rows),
        weights=pd.concat(all_weights, ignore_index=True) if all_weights else pd.DataFrame(),
        trades=pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame(),
        risk_snapshots=pd.concat(all_risk, ignore_index=True) if all_risk else pd.DataFrame(),
        optimizer_diagnostics=pd.concat(all_diag, ignore_index=True) if all_diag else pd.DataFrame(),
        acceptance_summary=pd.DataFrame(),
    )
    result.acceptance_summary = optimizer_acceptance_summary(result.optimizer_diagnostics, bt_cfg.min_solver_success_rate)
    if result.daily_returns.empty:
        raise ValueError("no optimized backtest returns were produced")

    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        result.daily_returns.to_csv(out / "optimized_daily_returns.csv", index=False)
        result.metrics.to_csv(out / "optimized_metrics.csv", index=False)
        result.weights.to_csv(out / "optimized_portfolio_weights.csv", index=False)
        result.trades.to_csv(out / "optimized_trades.csv", index=False)
        result.risk_snapshots.to_csv(out / "optimized_risk_snapshots.csv", index=False)
        result.optimizer_diagnostics.to_csv(out / "optimizer_diagnostics.csv", index=False)
        result.acceptance_summary.to_csv(out / "optimizer_acceptance_summary.csv", index=False)
        wealth_rows = []
        for (strategy, run_id), group in result.daily_returns.groupby(["strategy", "run_id"]):
            ordered = group.sort_values("date")
            for tier_col, tier in [("gross_return", "gross"), ("linear_net_return", "linear_net")]:
                wealth = cumulative_returns(ordered[tier_col])
                wealth_rows.append(
                    pd.DataFrame(
                        {"date": ordered["date"].to_numpy(), "run_id": run_id, "strategy": strategy, "cost_tier": tier, "wealth": wealth.to_numpy()}
                    )
                )
        pd.concat(wealth_rows, ignore_index=True).to_csv(out / "optimized_cumulative_wealth.csv", index=False)

    if persist:
        _persist_to_duckdb(con, result, bt_cfg.run_id_prefix)
    con.close()
    return result
