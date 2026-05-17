"""Week 7 risk, attribution, and stress-report pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.backtest.metrics import compute_performance_metrics
from src.risk.attribution import factor_attribution_full_sample, prepare_factor_frame, rolling_factor_attribution
from src.risk.drawdown import drawdown_series
from src.risk.risk_contribution import concentration_by_rebalance, latest_security_risk_contribution, sector_exposures
from src.risk.stress import correlation_breakdown_losses, factor_stress_losses, sector_stress_losses
from src.risk.var_es import historical_es, historical_var, rolling_historical_var_es, summarize_var_exceptions

TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class Week7RiskConfig:
    """Configuration for Week 7 risk reporting."""

    var_levels: tuple[float, ...] = (0.95, 0.99)
    var_window_days: int = 252
    min_var_window_days: int = 126
    rolling_factor_window_days: int = 252
    min_factor_obs: int = 126
    rolling_factor_step_days: int = 21
    risk_contribution_lookback_days: int = 252
    persist_prefix: str = "week7"


def load_risk_config(path: str | Path) -> Week7RiskConfig:
    """Load risk config from YAML."""
    with Path(path).open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    tail = raw.get("tail_risk", {})
    attr = raw.get("attribution", {})
    contrib = raw.get("risk_contribution", {})
    persist = raw.get("persistence", {})
    levels = tuple(float(x) for x in tail.get("var_levels", [0.95, 0.99]))
    return Week7RiskConfig(
        var_levels=levels,
        var_window_days=int(tail.get("var_window_days", 252)),
        min_var_window_days=int(tail.get("min_var_window_days", 126)),
        rolling_factor_window_days=int(attr.get("rolling_window_days", attr.get("rolling_window", 252))),
        min_factor_obs=int(attr.get("min_obs", 126)),
        rolling_factor_step_days=int(attr.get("rolling_step_days", 21)),
        risk_contribution_lookback_days=int(contrib.get("lookback_days", 252)),
        persist_prefix=str(persist.get("run_id_prefix", "week7")),
    )


def _read_csv_if_exists(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def _flatten_return_columns(df: pd.DataFrame, tier_cols: dict[str, str], *, source: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["date", "run_id", "strategy", "cost_tier", "return", "source"])
    out_parts: list[pd.DataFrame] = []
    frame = df.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    if "strategy" not in frame.columns:
        frame["strategy"] = frame["run_id"].astype(str)
    for tier, col in tier_cols.items():
        if col not in frame.columns:
            continue
        part = frame[["date", "run_id", "strategy", col]].copy()
        part = part.rename(columns={col: "return"})
        part["cost_tier"] = tier
        part["source"] = source
        out_parts.append(part)
    return pd.concat(out_parts, ignore_index=True) if out_parts else pd.DataFrame()


def read_return_artifacts(
    *,
    backtest_dir: str | Path | None = None,
    cost_dir: str | Path | None = None,
    optimized_dir: str | Path | None = None,
) -> pd.DataFrame:
    """Read Week 5 costed baseline and Week 6 optimized return artifacts.

    Week 5 costed outputs are preferred for baseline strategies because they
    contain gross, linear-net, spread-net, impact-net, and capacity-adjusted
    returns.  Week 4 is used only if Week 5 costed outputs are absent.
    """
    parts: list[pd.DataFrame] = []
    if cost_dir is not None:
        cost_path = Path(cost_dir) / "baseline_daily_returns_costed.csv"
        costed = _read_csv_if_exists(cost_path)
        parts.append(
            _flatten_return_columns(
                costed,
                {
                    "gross": "gross_return",
                    "linear_net": "linear_net_return",
                    "spread_net": "spread_net_return",
                    "impact_net": "impact_net_return",
                    "capacity_adjusted": "capacity_adjusted_return",
                },
                source="week5_costed_baseline",
            )
        )
    if not parts or all(p.empty for p in parts):
        if backtest_dir is not None:
            baseline = _read_csv_if_exists(Path(backtest_dir) / "baseline_daily_returns.csv")
            parts.append(
                _flatten_return_columns(
                    baseline,
                    {"gross": "gross_return", "linear_net": "linear_net_return"},
                    source="week4_baseline",
                )
            )
    if optimized_dir is not None:
        optimized = _read_csv_if_exists(Path(optimized_dir) / "optimized_daily_returns.csv")
        parts.append(
            _flatten_return_columns(
                optimized,
                {"gross": "gross_return", "linear_net": "linear_net_return"},
                source="week6_optimized",
            )
        )
    out = pd.concat([p for p in parts if p is not None and not p.empty], ignore_index=True) if parts else pd.DataFrame()
    if out.empty:
        raise FileNotFoundError("No return artifacts found. Run Week 4/5/6 pipelines first.")
    out["return"] = pd.to_numeric(out["return"], errors="coerce")
    out = out.dropna(subset=["date", "run_id", "strategy", "cost_tier", "return"])
    return out.sort_values(["run_id", "cost_tier", "date"]).reset_index(drop=True)


def _read_factor_benchmarks(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT factor_date, mkt_rf, smb, hml, rmw, cma, mom, rf
        FROM factor_benchmarks_daily
        ORDER BY factor_date
        """
    ).fetchdf()


def _read_security_master(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """
        SELECT security_id, ticker, COALESCE(gics_sector, sector, 'Unknown') AS sector, gics_sector
        FROM security_master
        """
    ).fetchdf()


def _read_weights_for_returns(con: duckdb.DuckDBPyConnection, returns_long: pd.DataFrame) -> pd.DataFrame:
    """Read weight rows and map Week 5 costed run IDs back to Week 4 weights."""
    weights = con.execute(
        """
        SELECT run_id, rebalance_date, security_id, pretrade_weight, target_weight, posttrade_weight
        FROM portfolio_weights
        WHERE run_id LIKE 'week4_%' OR run_id LIKE 'week6_%'
        ORDER BY run_id, rebalance_date, security_id
        """
    ).fetchdf()
    if weights.empty:
        return weights
    weights["rebalance_date"] = pd.to_datetime(weights["rebalance_date"])
    weights["security_id"] = weights["security_id"].astype(str)

    # Duplicate Week 4 weights under Week 5 run_ids so costed baseline tiers can
    # receive the same exposure/risk-contribution diagnostics.
    needed_run_ids = sorted(returns_long["run_id"].astype(str).unique())
    duplicates: list[pd.DataFrame] = [weights]
    for run_id in needed_run_ids:
        if not run_id.startswith("week5_"):
            continue
        source_run = "week4_" + run_id.replace("week5_", "")
        source = weights.loc[weights["run_id"] == source_run].copy()
        if source.empty:
            continue
        source["run_id"] = run_id
        duplicates.append(source)
    out = pd.concat(duplicates, ignore_index=True)
    return out.loc[out["run_id"].isin(needed_run_ids)].reset_index(drop=True)


def _read_return_matrix(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    prices = con.execute(
        """
        SELECT security_id, trade_date, ret_adj
        FROM prices_daily
        ORDER BY trade_date, security_id
        """
    ).fetchdf()
    if prices.empty:
        return pd.DataFrame()
    prices["trade_date"] = pd.to_datetime(prices["trade_date"])
    prices["security_id"] = prices["security_id"].astype(str)
    return prices.pivot(index="trade_date", columns="security_id", values="ret_adj").sort_index().astype(float)


def build_tail_risk_outputs(returns_long: pd.DataFrame, config: Week7RiskConfig) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create tail-risk summary, timeline, and exception summary."""
    summary_rows: list[dict[str, object]] = []
    timelines: list[pd.DataFrame] = []
    for (run_id, strategy, cost_tier), group in returns_long.groupby(["run_id", "strategy", "cost_tier"], sort=True):
        ordered = group.sort_values("date")
        ret = ordered.set_index("date")["return"].astype(float)
        row: dict[str, object] = {"run_id": run_id, "strategy": strategy, "cost_tier": cost_tier, "n_days": int(ret.notna().sum())}
        for level in config.var_levels:
            suffix = str(int(round(level * 100)))
            row[f"var_{suffix}"] = historical_var(ret, level=level)
            row[f"es_{suffix}"] = historical_es(ret, level=level)
        summary_rows.append(row)

        timeline = rolling_historical_var_es(
            ret,
            levels=config.var_levels,
            window=config.var_window_days,
            min_periods=config.min_var_window_days,
        ).reset_index().rename(columns={"index": "date"})
        timeline["run_id"] = run_id
        timeline["strategy"] = strategy
        timeline["cost_tier"] = cost_tier
        timelines.append(timeline)
    timeline_df = pd.concat(timelines, ignore_index=True) if timelines else pd.DataFrame()
    exception_summary = summarize_var_exceptions(timeline_df, levels=config.var_levels) if not timeline_df.empty else pd.DataFrame()
    return pd.DataFrame(summary_rows), timeline_df, exception_summary


def build_drawdown_output(returns_long: pd.DataFrame) -> pd.DataFrame:
    """Create drawdown timeline for all run/cost-tier combinations."""
    rows: list[pd.DataFrame] = []
    for (run_id, strategy, cost_tier), group in returns_long.groupby(["run_id", "strategy", "cost_tier"], sort=True):
        ordered = group.sort_values("date")
        dd = drawdown_series(ordered.set_index("date")["return"]).reset_index().rename(columns={"index": "date"})
        dd["run_id"] = run_id
        dd["strategy"] = strategy
        dd["cost_tier"] = cost_tier
        rows.append(dd)
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def build_performance_risk_summary(returns_long: pd.DataFrame, tail_summary: pd.DataFrame) -> pd.DataFrame:
    """Compute performance metrics and join full-sample tail risk."""
    rows: list[dict[str, object]] = []
    for (run_id, strategy, cost_tier), group in returns_long.groupby(["run_id", "strategy", "cost_tier"], sort=True):
        ordered = group.sort_values("date")
        row = compute_performance_metrics(ordered["return"])
        row.update({"run_id": run_id, "strategy": strategy, "cost_tier": cost_tier})
        rows.append(row)
    perf = pd.DataFrame(rows)
    if not tail_summary.empty:
        perf = perf.merge(tail_summary, on=["run_id", "strategy", "cost_tier"], how="left")
    return perf


def _attach_strategy_cost_tier_to_exposures(expo: pd.DataFrame, returns_long: pd.DataFrame) -> pd.DataFrame:
    if expo.empty:
        return expo
    meta = returns_long[["run_id", "strategy", "cost_tier"]].drop_duplicates()
    return expo.merge(meta, on="run_id", how="left")


def _latest_sector_exposures(sector_exposure: pd.DataFrame) -> pd.DataFrame:
    if sector_exposure.empty:
        return sector_exposure
    frame = sector_exposure.copy()
    frame["rebalance_date"] = pd.to_datetime(frame["rebalance_date"])
    last_dates = frame.groupby("run_id")["rebalance_date"].transform("max")
    return frame.loc[frame["rebalance_date"] == last_dates].copy()


def build_risk_acceptance_summary(
    performance: pd.DataFrame,
    attribution: pd.DataFrame,
    sector_exposure: pd.DataFrame,
    stress: pd.DataFrame,
) -> pd.DataFrame:
    """Build pass/fail risk reporting completeness summary."""
    rows: list[dict[str, object]] = []
    attr_keys = set(map(tuple, attribution[["run_id", "strategy", "cost_tier"]].drop_duplicates().to_numpy())) if not attribution.empty else set()
    sector_ids = set(sector_exposure["run_id"].astype(str).unique()) if not sector_exposure.empty else set()
    stress_keys = set(map(tuple, stress[["run_id", "strategy", "cost_tier"]].drop_duplicates().to_numpy())) if not stress.empty else set()
    for _, row in performance.iterrows():
        key = (row["run_id"], row["strategy"], row["cost_tier"])
        has_var_es = all(pd.notna(row.get(col)) for col in ["var_95", "es_95", "var_99", "es_99"] if col in performance.columns)
        has_drawdown = pd.notna(row.get("max_drawdown"))
        has_factor = key in attr_keys
        has_sector = str(row["run_id"]) in sector_ids
        has_stress = key in stress_keys
        passed = bool(has_var_es and has_drawdown and has_factor and has_sector and has_stress)
        rows.append(
            {
                "run_id": row["run_id"],
                "strategy": row["strategy"],
                "cost_tier": row["cost_tier"],
                "has_var_es": has_var_es,
                "has_drawdown": has_drawdown,
                "has_factor_attribution": has_factor,
                "has_sector_exposure": has_sector,
                "has_stress_losses": has_stress,
                "passed": passed,
            }
        )
    return pd.DataFrame(rows)


def persist_week7_risk_snapshots(
    db_path: str | Path,
    performance: pd.DataFrame,
    attribution: pd.DataFrame,
    returns_long: pd.DataFrame,
    *,
    run_id_prefix: str = "week7",
) -> None:
    """Persist a compact Week 7 risk snapshot to the existing risk_snapshot table."""
    if performance.empty:
        return
    last_dates = returns_long.groupby(["run_id", "strategy", "cost_tier"])["date"].max().reset_index()
    attr_cols = ["run_id", "strategy", "cost_tier", "beta_mkt_rf", "residual_vol_annualized"]
    attr = attribution[attr_cols].copy() if not attribution.empty and set(attr_cols).issubset(attribution.columns) else pd.DataFrame()
    rows = performance.merge(last_dates, on=["run_id", "strategy", "cost_tier"], how="left")
    if not attr.empty:
        rows = rows.merge(attr, on=["run_id", "strategy", "cost_tier"], how="left")
    else:
        rows["beta_mkt_rf"] = np.nan
        rows["residual_vol_annualized"] = np.nan

    out = pd.DataFrame(
        {
            "run_id": [f"{run_id_prefix}_{r.run_id}_{r.cost_tier}" for r in rows.itertuples()],
            "asof_date": pd.to_datetime(rows["date"]).dt.date,
            "ex_ante_vol": rows.get("annualized_volatility", pd.Series(np.nan, index=rows.index)),
            "var_95": rows.get("var_95", pd.Series(np.nan, index=rows.index)),
            "var_99": rows.get("var_99", pd.Series(np.nan, index=rows.index)),
            "es_95": rows.get("es_95", pd.Series(np.nan, index=rows.index)),
            "es_99": rows.get("es_99", pd.Series(np.nan, index=rows.index)),
            "gross_exposure": 1.0,
            "net_exposure": 1.0,
            "turnover_1m": rows.get("avg_one_way_turnover", pd.Series(np.nan, index=rows.index)),
            "max_drawdown": rows.get("max_drawdown", pd.Series(np.nan, index=rows.index)),
            "beta": rows.get("beta_mkt_rf", pd.Series(np.nan, index=rows.index)),
            "tracking_error": rows.get("residual_vol_annualized", pd.Series(np.nan, index=rows.index)),
        }
    )
    con = duckdb.connect(str(db_path))
    try:
        con.execute("DELETE FROM risk_snapshot WHERE run_id LIKE ?", [f"{run_id_prefix}_%"])
        con.register("_week7_risk_snapshot", out)
        con.execute(
            """
            INSERT INTO risk_snapshot
            SELECT run_id, asof_date, ex_ante_vol, var_95, var_99, es_95, es_99,
                   gross_exposure, net_exposure, turnover_1m, max_drawdown, beta, tracking_error
            FROM _week7_risk_snapshot
            """
        )
    finally:
        con.close()


def run_risk_report(
    *,
    db_path: str | Path,
    risk_config_path: str | Path,
    backtest_dir: str | Path | None,
    cost_dir: str | Path | None,
    optimized_dir: str | Path | None,
    output_dir: str | Path,
    persist: bool = True,
) -> dict[str, int]:
    """Run the Week 7 risk and attribution pipeline."""
    config = load_risk_config(risk_config_path)
    returns_long = read_return_artifacts(backtest_dir=backtest_dir, cost_dir=cost_dir, optimized_dir=optimized_dir)

    con = duckdb.connect(str(db_path))
    try:
        factors = _read_factor_benchmarks(con)
        security_master = _read_security_master(con)
        weights = _read_weights_for_returns(con, returns_long)
        returns_wide = _read_return_matrix(con)
    finally:
        con.close()

    factors = prepare_factor_frame(factors)
    tail_summary, var_timeline, exception_summary = build_tail_risk_outputs(returns_long, config)
    performance = build_performance_risk_summary(returns_long, tail_summary)
    drawdowns = build_drawdown_output(returns_long)
    attribution = factor_attribution_full_sample(returns_long, factors, min_obs=config.min_factor_obs)
    rolling_attr = rolling_factor_attribution(
        returns_long,
        factors,
        window=config.rolling_factor_window_days,
        min_obs=config.min_factor_obs,
        step=config.rolling_factor_step_days,
    )

    sector_expo = sector_exposures(weights, security_master)
    sector_expo = _attach_strategy_cost_tier_to_exposures(sector_expo, returns_long)
    concentration = concentration_by_rebalance(weights)
    concentration = _attach_strategy_cost_tier_to_exposures(concentration, returns_long)
    concentration_summary = (
        concentration.groupby(["run_id", "strategy", "cost_tier"], sort=True)
        .agg(
            avg_herfindahl=("herfindahl", "mean"),
            max_herfindahl=("herfindahl", "max"),
            avg_effective_n=("effective_n", "mean"),
            min_effective_n=("effective_n", "min"),
            avg_top_10_weight=("top_10_weight", "mean"),
            max_weight=("max_weight", "max"),
        )
        .reset_index()
        if not concentration.empty
        else pd.DataFrame()
    )

    sec_rc, sector_rc = latest_security_risk_contribution(
        weights,
        returns_wide,
        security_master,
        lookback_days=config.risk_contribution_lookback_days,
    )
    sec_rc = _attach_strategy_cost_tier_to_exposures(sec_rc, returns_long) if not sec_rc.empty else sec_rc
    sector_rc = _attach_strategy_cost_tier_to_exposures(sector_rc, returns_long) if not sector_rc.empty else sector_rc

    latest_sector = _latest_sector_exposures(sector_expo)
    stress = pd.concat(
        [
            factor_stress_losses(attribution),
            sector_stress_losses(latest_sector),
            correlation_breakdown_losses(performance),
        ],
        ignore_index=True,
    )
    acceptance = build_risk_acceptance_summary(performance, attribution, sector_expo, stress)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    returns_long.to_csv(out / "risk_input_returns_long.csv", index=False)
    performance.to_csv(out / "risk_performance_summary.csv", index=False)
    tail_summary.to_csv(out / "tail_risk_summary.csv", index=False)
    var_timeline.to_csv(out / "var_es_timeline.csv", index=False)
    exception_summary.to_csv(out / "var_exception_summary.csv", index=False)
    drawdowns.to_csv(out / "drawdown_timeseries.csv", index=False)
    attribution.to_csv(out / "factor_attribution_full_sample.csv", index=False)
    rolling_attr.to_csv(out / "rolling_factor_attribution.csv", index=False)
    sector_expo.to_csv(out / "sector_exposures.csv", index=False)
    concentration.to_csv(out / "concentration_by_rebalance.csv", index=False)
    concentration_summary.to_csv(out / "concentration_summary.csv", index=False)
    sec_rc.to_csv(out / "security_risk_contribution_latest.csv", index=False)
    sector_rc.to_csv(out / "sector_risk_contribution_latest.csv", index=False)
    stress.to_csv(out / "stress_scenario_losses.csv", index=False)
    acceptance.to_csv(out / "risk_acceptance_summary.csv", index=False)

    if persist:
        persist_week7_risk_snapshots(
            db_path,
            performance,
            attribution,
            returns_long,
            run_id_prefix=config.persist_prefix,
        )

    return {
        "return_rows": int(len(returns_long)),
        "performance_rows": int(len(performance)),
        "tail_risk_rows": int(len(tail_summary)),
        "factor_attribution_rows": int(len(attribution)),
        "rolling_attribution_rows": int(len(rolling_attr)),
        "sector_exposure_rows": int(len(sector_expo)),
        "security_risk_contribution_rows": int(len(sec_rc)),
        "stress_rows": int(len(stress)),
        "acceptance_rows": int(len(acceptance)),
        "acceptance_passed": int(acceptance["passed"].sum()) if not acceptance.empty else 0,
    }
