"""Week 4 baseline portfolio backtest engine.

This engine is intentionally simple and audit-friendly. It uses monthly PIT signal
rows, applies target weights after the signal date close, marks portfolios to market
with daily adjusted returns, and writes weights/trades/risk snapshots for review.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from src.backtest.metrics import compute_performance_metrics, cumulative_returns, max_drawdown
from src.portfolio.baseline import StrategySpec, build_weights_for_signal_date


@dataclass(frozen=True)
class BaselineBacktestConfig:
    """Runtime parameters for Week 4 baseline backtests."""

    starting_value: float = 10_000_000.0
    linear_cost_bps: float = 5.0
    run_id_prefix: str = "week4"


@dataclass
class BaselineBacktestResult:
    """Container for all output tables from baseline backtests."""

    daily_returns: pd.DataFrame
    metrics: pd.DataFrame
    weights: pd.DataFrame
    trades: pd.DataFrame
    risk_snapshots: pd.DataFrame
    constraint_diagnostics: pd.DataFrame


def _read_prices(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    prices = con.execute(
        """
        SELECT security_id, trade_date, adj_close, ret_adj, dollar_volume
        FROM prices_daily
        ORDER BY trade_date, security_id
        """
    ).fetchdf()
    if prices.empty:
        raise ValueError("prices_daily is empty; run Week 2 data pipeline first")
    prices["trade_date"] = pd.to_datetime(prices["trade_date"])
    prices["security_id"] = prices["security_id"].astype(str)
    if "ret_adj" not in prices.columns or prices["ret_adj"].isna().all():
        prices["ret_adj"] = prices.groupby("security_id")["adj_close"].pct_change()
    return prices


def _read_signals(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    signals = con.execute(
        """
        SELECT *
        FROM factor_signals_monthly
        ORDER BY signal_date, security_id
        """
    ).fetchdf()
    if signals.empty:
        raise ValueError("factor_signals_monthly is empty; run Week 3 signal pipeline first")
    signals["signal_date"] = pd.to_datetime(signals["signal_date"])
    signals["security_id"] = signals["security_id"].astype(str)
    return signals


def _return_matrix(prices: pd.DataFrame) -> pd.DataFrame:
    returns = prices.pivot(index="trade_date", columns="security_id", values="ret_adj").sort_index()
    return returns.astype(float)


def _price_matrix(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pivot(index="trade_date", columns="security_id", values="adj_close").sort_index().astype(float)


def _nearest_price_row(price_wide: pd.DataFrame, asof: pd.Timestamp) -> pd.Series:
    eligible_dates = price_wide.index[price_wide.index <= asof]
    if len(eligible_dates) == 0:
        return pd.Series(dtype=float)
    return price_wide.loc[eligible_dates[-1]]


def _build_strategy_daily_returns(
    signals: pd.DataFrame,
    returns: pd.DataFrame,
    price_wide: pd.DataFrame,
    spec: StrategySpec,
    config: BaselineBacktestConfig,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    signal_dates = sorted(pd.to_datetime(signals["signal_date"].drop_duplicates()))
    previous_weights = pd.Series(dtype=float)
    gross_parts: list[pd.DataFrame] = []
    weights_rows: list[dict[str, object]] = []
    trade_rows: list[dict[str, object]] = []
    risk_rows: list[dict[str, object]] = []
    diagnostic_rows: list[dict[str, object]] = []
    cumulative_gross_returns: list[float] = []

    for i, signal_date in enumerate(signal_dates):
        frame = signals.loc[signals["signal_date"] == signal_date].copy()
        target_weights, diagnostics = build_weights_for_signal_date(frame, spec, previous_weights=previous_weights)
        if target_weights.empty or float(target_weights.sum()) <= 0:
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
        linear_cost_return = float(traded_weight_abs.sum() * config.linear_cost_bps / 10_000.0)
        linear_net = gross.copy()
        linear_net.iloc[0] = linear_net.iloc[0] - linear_cost_return

        daily = pd.DataFrame(
            {
                "date": period_dates,
                "run_id": f"{config.run_id_prefix}_{spec.name}",
                "strategy": spec.name,
                "gross_return": gross.to_numpy(dtype=float),
                "linear_net_return": linear_net.to_numpy(dtype=float),
                "linear_cost_return": [linear_cost_return] + [0.0] * (len(period_dates) - 1),
            }
        )
        gross_parts.append(daily)
        cumulative_gross_returns.extend(gross.to_list())

        run_id = f"{config.run_id_prefix}_{spec.name}"
        price_row = _nearest_price_row(price_wide, signal_date)
        for security_id in all_names:
            pre_w = float(prev.get(security_id, 0.0))
            target_w = float(targ.get(security_id, 0.0))
            if abs(pre_w) > 0 or abs(target_w) > 0:
                weights_rows.append(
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
                notional_signed = trade_weight * config.starting_value
                shares = notional_signed / px if px and not np.isnan(px) and px > 0 else np.nan
                trade_rows.append(
                    {
                        "run_id": run_id,
                        "trade_date": signal_date.date(),
                        "security_id": security_id,
                        "shares_traded": shares,
                        "notional_traded": abs(notional_signed),
                        "estimated_linear_cost": abs(notional_signed) * config.linear_cost_bps / 10_000.0,
                        "estimated_spread_cost": 0.0,
                        "estimated_impact_cost": 0.0,
                        "participation_rate": np.nan,
                    }
                )

        gross_so_far = pd.Series(cumulative_gross_returns)
        risk_rows.append(
            {
                "run_id": run_id,
                "asof_date": signal_date.date(),
                "ex_ante_vol": np.nan,
                "var_95": np.nan,
                "var_99": np.nan,
                "es_95": np.nan,
                "es_99": np.nan,
                "gross_exposure": float(target_weights.abs().sum()),
                "net_exposure": float(target_weights.sum()),
                "turnover_1m": float(0.5 * traded_weight_abs.sum()),
                "max_drawdown": max_drawdown(gross_so_far),
                "beta": np.nan,
                "tracking_error": np.nan,
            }
        )
        diagnostic_rows.append(
            {
                "run_id": run_id,
                "strategy": spec.name,
                "rebalance_date": signal_date.date(),
                "fully_invested_error": diagnostics.fully_invested_error,
                "max_weight_breach": diagnostics.max_weight_breach,
                "min_weight_breach": diagnostics.min_weight_breach,
                "turnover": diagnostics.turnover,
                "n_names": int((target_weights > 0).sum()),
            }
        )
        previous_weights = target_weights

    daily_returns = pd.concat(gross_parts, ignore_index=True) if gross_parts else pd.DataFrame()
    weights = pd.DataFrame(weights_rows)
    trades = pd.DataFrame(trade_rows)
    risk = pd.DataFrame(risk_rows)
    diagnostics_df = pd.DataFrame(diagnostic_rows)
    return daily_returns, weights, trades, risk, diagnostics_df


def run_baseline_backtests(
    db_path: str | Path,
    strategy_specs: list[StrategySpec],
    config: BaselineBacktestConfig | None = None,
    output_dir: str | Path | None = None,
    persist: bool = True,
) -> BaselineBacktestResult:
    """Run Week 4 baseline backtests and optionally persist outputs."""
    cfg = config or BaselineBacktestConfig()
    con = duckdb.connect(str(db_path))
    prices = _read_prices(con)
    signals = _read_signals(con)
    returns = _return_matrix(prices)
    price_wide = _price_matrix(prices)

    all_daily: list[pd.DataFrame] = []
    all_weights: list[pd.DataFrame] = []
    all_trades: list[pd.DataFrame] = []
    all_risk: list[pd.DataFrame] = []
    all_diag: list[pd.DataFrame] = []
    metric_rows: list[dict[str, object]] = []

    for spec in strategy_specs:
        daily, weights, trades, risk, diag = _build_strategy_daily_returns(signals, returns, price_wide, spec, cfg)
        if daily.empty:
            continue
        run_id = f"{cfg.run_id_prefix}_{spec.name}"
        gross = daily.set_index("date")["gross_return"]
        linear_net = daily.set_index("date")["linear_net_return"]
        turnover_series = diag.set_index("rebalance_date")["turnover"] if not diag.empty else None
        for tier, series in [("gross", gross), ("linear_net", linear_net)]:
            row = compute_performance_metrics(series, turnover=turnover_series)
            row.update({"run_id": run_id, "strategy": spec.name, "cost_tier": tier})
            metric_rows.append(row)
        all_daily.append(daily)
        all_weights.append(weights)
        all_trades.append(trades)
        all_risk.append(risk)
        all_diag.append(diag)

    result = BaselineBacktestResult(
        daily_returns=pd.concat(all_daily, ignore_index=True) if all_daily else pd.DataFrame(),
        metrics=pd.DataFrame(metric_rows),
        weights=pd.concat(all_weights, ignore_index=True) if all_weights else pd.DataFrame(),
        trades=pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame(),
        risk_snapshots=pd.concat(all_risk, ignore_index=True) if all_risk else pd.DataFrame(),
        constraint_diagnostics=pd.concat(all_diag, ignore_index=True) if all_diag else pd.DataFrame(),
    )

    if result.daily_returns.empty:
        raise ValueError("no baseline backtest returns were produced")

    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        result.daily_returns.to_csv(out / "baseline_daily_returns.csv", index=False)
        result.metrics.to_csv(out / "baseline_metrics.csv", index=False)
        result.weights.to_csv(out / "baseline_portfolio_weights.csv", index=False)
        result.trades.to_csv(out / "baseline_trades.csv", index=False)
        result.risk_snapshots.to_csv(out / "baseline_risk_snapshots.csv", index=False)
        result.constraint_diagnostics.to_csv(out / "baseline_constraint_diagnostics.csv", index=False)

        # Convenience cumulative wealth table for dashboard/reporting.
        wealth_rows = []
        for (strategy, run_id), group in result.daily_returns.groupby(["strategy", "run_id"]):
            ordered = group.sort_values("date")
            for tier_col, tier in [("gross_return", "gross"), ("linear_net_return", "linear_net")]:
                wealth = cumulative_returns(ordered[tier_col])
                wealth_rows.append(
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
        pd.concat(wealth_rows, ignore_index=True).to_csv(out / "baseline_cumulative_wealth.csv", index=False)

    if persist:
        _persist_to_duckdb(con, result, run_id_prefix=cfg.run_id_prefix)

    con.close()
    return result


def _persist_to_duckdb(
    con: duckdb.DuckDBPyConnection,
    result: BaselineBacktestResult,
    run_id_prefix: str,
) -> None:
    """Persist Week 4 weights, trades, and risk snapshots to existing tables."""
    prefix = f"{run_id_prefix}_%"
    con.execute("DELETE FROM portfolio_weights WHERE run_id LIKE ?", [prefix])
    con.execute("DELETE FROM executions WHERE run_id LIKE ?", [prefix])
    con.execute("DELETE FROM risk_snapshot WHERE run_id LIKE ?", [prefix])

    if not result.weights.empty:
        con.register("_week4_weights", result.weights)
        con.execute(
            """
            INSERT INTO portfolio_weights
            SELECT run_id, rebalance_date, security_id, pretrade_weight, target_weight, posttrade_weight
            FROM _week4_weights
            """
        )
    if not result.trades.empty:
        con.register("_week4_trades", result.trades)
        con.execute(
            """
            INSERT INTO executions
            SELECT run_id, trade_date, security_id, shares_traded, notional_traded,
                   estimated_linear_cost, estimated_spread_cost, estimated_impact_cost, participation_rate
            FROM _week4_trades
            """
        )
    if not result.risk_snapshots.empty:
        con.register("_week4_risk", result.risk_snapshots)
        con.execute(
            """
            INSERT INTO risk_snapshot
            SELECT run_id, asof_date, ex_ante_vol, var_95, var_99, es_95, es_99,
                   gross_exposure, net_exposure, turnover_1m, max_drawdown, beta, tracking_error
            FROM _week4_risk
            """
        )
