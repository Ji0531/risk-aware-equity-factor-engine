"""Week 8 conservative regime overlay pipeline.

This pipeline is deliberately a post-construction risk overlay.  It scales
existing Week 5/6 strategy returns using prior-only stress states and produces an
ablation table.  It does not rotate factors, predict next regimes for alpha, or
retune signal weights.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.backtest.metrics import cumulative_returns, max_drawdown
from src.regime.exposure_policy import (
    ExposurePolicyConfig,
    apply_rule_based_overlay,
    build_exposure_policy,
    build_regime_ablation,
    build_regime_acceptance_summary,
    compute_overlay_metrics,
    returns_artifacts_to_long,
    write_failure_memo,
)
from src.regime.hmm import hmm_disabled_report
from src.regime.rule_based import (
    RegimeRuleConfig,
    attach_macro_features,
    build_market_proxy_from_prices,
    classify_rule_based_regimes,
    summarize_regime_states,
)
from src.risk.var_es import historical_es, historical_var, rolling_historical_var_es


@dataclass(frozen=True)
class Week8RegimeResult:
    """Summary of Week 8 pipeline outputs."""

    output_dir: str
    regime_rows: int
    overlay_return_rows: int
    metric_rows: int
    ablation_rows: int
    acceptance_rows: int
    passed_count: int
    risk_snapshot_rows: int


def _bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return bool(value)


def load_regime_config(path: str | Path) -> tuple[RegimeRuleConfig, ExposurePolicyConfig, dict[str, Any]]:
    """Load Week 8 regime configuration from YAML."""
    with Path(path).open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    features = raw.get("features", {})
    rule = raw.get("rule_based", {})
    policy = raw.get("exposure_policy", {})
    gate = raw.get("acceptance_gate", {})
    rule_cfg = RegimeRuleConfig(
        realized_vol_21d_enabled=_bool(features.get("realized_vol_21d"), True),
        realized_vol_63d_enabled=_bool(features.get("realized_vol_63d"), True),
        market_drawdown_enabled=_bool(features.get("market_drawdown"), True),
        vix_proxy_enabled=_bool(features.get("vix_proxy"), False),
        credit_spread_enabled=_bool(features.get("credit_spread"), False),
        term_spread_enabled=_bool(features.get("term_spread"), False),
        stress_vol_quantile=float(rule.get("stress_vol_quantile", 0.90)),
        elevated_vol_quantile=float(rule.get("elevated_vol_quantile", 0.75)),
        stress_drawdown_threshold=float(rule.get("stress_drawdown_threshold", -0.10)),
        elevated_drawdown_threshold=float(rule.get("elevated_drawdown_threshold", -0.05)),
        stress_vix_quantile=float(rule.get("stress_vix_quantile", 0.90)),
        stress_credit_quantile=float(rule.get("stress_credit_quantile", 0.90)),
        stress_term_spread_threshold=float(rule.get("stress_term_spread_threshold", 0.00)),
        min_history_days=int(rule.get("min_history_days", 252)),
        momentum_crash_drawdown_threshold=float(rule.get("momentum_crash_drawdown_threshold", -0.10)),
        momentum_crash_rebound_21d_threshold=float(rule.get("momentum_crash_rebound_21d_threshold", 0.05)),
    )
    policy_cfg = ExposurePolicyConfig(
        exposure_scale_normal=float(rule.get("exposure_scale_normal", policy.get("exposure_scale_normal", 1.00))),
        exposure_scale_elevated=float(rule.get("exposure_scale_elevated", policy.get("exposure_scale_elevated", 0.85))),
        exposure_scale_stress=float(rule.get("exposure_scale_stress", policy.get("exposure_scale_stress", 0.70))),
        exposure_scale_momentum_crash=float(
            rule.get("exposure_scale_momentum_crash", policy.get("exposure_scale_momentum_crash", 0.50))
        ),
        turnover_gate_normal=float(policy.get("turnover_gate_normal", 1.00)),
        turnover_gate_elevated=float(policy.get("turnover_gate_elevated", 0.75)),
        turnover_gate_stress=float(rule.get("turnover_gate_stress_multiplier", policy.get("turnover_gate_stress", 0.50))),
        rebalance_threshold_normal=float(policy.get("rebalance_threshold_normal", 1.00)),
        rebalance_threshold_elevated=float(policy.get("rebalance_threshold_elevated", 1.50)),
        rebalance_threshold_stress=float(
            rule.get("rebalance_threshold_stress_multiplier", policy.get("rebalance_threshold_stress", 2.00))
        ),
        scale_change_cost_bps=float(policy.get("scale_change_cost_bps", 2.0)),
        max_turnover_increase_allowed=float(gate.get("max_turnover_increase_allowed", 0.05)),
        allowed_sharpe_decay=float(gate.get("allowed_sharpe_decay", 0.10)),
        require_downside_improvement=_bool(gate.get("require_net_of_cost_downside_improvement_or_failure_memo"), True),
    )
    return rule_cfg, policy_cfg, raw


def _read_prices(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    prices = con.execute(
        """
        SELECT security_id, trade_date, ret_adj, adj_close, dollar_volume
        FROM prices_daily
        ORDER BY trade_date, security_id
        """
    ).fetchdf()
    if prices.empty:
        raise ValueError("prices_daily is empty; run Week 2 data pipeline first")
    return prices


def _read_macro(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    try:
        return con.execute(
            """
            SELECT series_id, observation_date, release_date, value
            FROM macro_observations_pti
            ORDER BY release_date, series_id
            """
        ).fetchdf()
    except Exception:
        return pd.DataFrame()


def _read_csv_if_exists(path: Path) -> pd.DataFrame:
    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def read_strategy_return_artifacts(cost_dir: str | Path, optimized_dir: str | Path) -> pd.DataFrame:
    """Read Week 5/6 artifacts and return a common long return table."""
    cost_path = Path(cost_dir) / "baseline_daily_returns_costed.csv"
    opt_path = Path(optimized_dir) / "optimized_daily_returns.csv"
    baseline = _read_csv_if_exists(cost_path)
    optimized = _read_csv_if_exists(opt_path)
    return returns_artifacts_to_long(baseline_costed=baseline, optimized_daily=optimized)


def build_cumulative_wealth_overlay(overlay_returns: pd.DataFrame) -> pd.DataFrame:
    """Build base and overlay cumulative wealth paths for dashboarding."""
    frames: list[pd.DataFrame] = []
    for keys, group in overlay_returns.groupby(["base_run_id", "overlay_run_id", "strategy", "cost_tier"], sort=True):
        base_run_id, overlay_run_id, strategy, cost_tier = keys
        ordered = group.sort_values("date")
        for variant, col, run_id in [
            ("base", "base_return", base_run_id),
            ("rule_based_overlay", "overlay_return", overlay_run_id),
        ]:
            frames.append(
                pd.DataFrame(
                    {
                        "date": ordered["date"].to_numpy(),
                        "run_id": run_id,
                        "base_run_id": base_run_id,
                        "strategy": strategy,
                        "cost_tier": cost_tier,
                        "variant": variant,
                        "wealth": cumulative_returns(ordered[col]).to_numpy(),
                    }
                )
            )
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def build_momentum_crash_filter_report(regime_policy: pd.DataFrame, overlay_returns: pd.DataFrame) -> pd.DataFrame:
    """Summarize how often the momentum crash filter activates for momentum strategies."""
    if overlay_returns.empty:
        return pd.DataFrame()
    momentum = overlay_returns[overlay_returns["strategy"].str.contains("momentum", case=False, na=False)].copy()
    if momentum.empty:
        return pd.DataFrame()
    return momentum.groupby(["strategy", "cost_tier"], as_index=False).agg(
        n_days=("date", "count"),
        active_days=("momentum_crash_filter_active", "sum"),
        avg_effective_exposure=("effective_exposure_scale", "mean"),
        min_effective_exposure=("effective_exposure_scale", "min"),
        avg_return_base=("base_return", "mean"),
        avg_return_overlay=("overlay_return", "mean"),
    )


def _risk_snapshots_from_overlay(overlay_returns: pd.DataFrame, min_periods: int = 126, window: int = 252) -> pd.DataFrame:
    """Build monthly Week 8 risk snapshots for DuckDB persistence."""
    rows: list[dict[str, object]] = []
    for (overlay_run_id, strategy, cost_tier), group in overlay_returns.groupby(
        ["overlay_run_id", "strategy", "cost_tier"], sort=True
    ):
        ordered = group.sort_values("date").copy()
        series = pd.Series(pd.to_numeric(ordered["overlay_return"], errors="coerce").to_numpy(), index=pd.to_datetime(ordered["date"]))
        if len(series.dropna()) < min_periods:
            continue
        var_es = rolling_historical_var_es(series, levels=(0.95, 0.99), window=window, min_periods=min_periods)
        monthly_dates = pd.Series(series.index).groupby(pd.Series(series.index).dt.to_period("M")).max().to_list()
        for dt in monthly_dates:
            if dt not in var_es.index:
                continue
            upto = series.loc[:dt]
            if len(upto.dropna()) < min_periods:
                continue
            scale_upto = ordered.loc[pd.to_datetime(ordered["date"]) <= dt, "effective_exposure_scale"]
            turnover_upto = ordered.loc[pd.to_datetime(ordered["date"]) <= dt, "exposure_scale_change_abs"]
            row = {
                "run_id": str(overlay_run_id),
                "asof_date": pd.Timestamp(dt).date(),
                "ex_ante_vol": float(upto.tail(window).std(ddof=1) * np.sqrt(252)) if len(upto.tail(window)) >= 2 else np.nan,
                "var_95": float(var_es.loc[dt, "var_95"]) if pd.notna(var_es.loc[dt, "var_95"]) else np.nan,
                "var_99": float(var_es.loc[dt, "var_99"]) if pd.notna(var_es.loc[dt, "var_99"]) else np.nan,
                "es_95": float(var_es.loc[dt, "es_95"]) if pd.notna(var_es.loc[dt, "es_95"]) else np.nan,
                "es_99": float(var_es.loc[dt, "es_99"]) if pd.notna(var_es.loc[dt, "es_99"]) else np.nan,
                "gross_exposure": float(scale_upto.iloc[-1]) if not scale_upto.empty else np.nan,
                "net_exposure": float(scale_upto.iloc[-1]) if not scale_upto.empty else np.nan,
                "turnover_1m": float(turnover_upto.tail(21).sum()) if not turnover_upto.empty else 0.0,
                "max_drawdown": max_drawdown(upto),
                "beta": np.nan,
                "tracking_error": np.nan,
            }
            rows.append(row)
    return pd.DataFrame(rows)


def _persist_risk_snapshots(con: duckdb.DuckDBPyConnection, snapshots: pd.DataFrame) -> None:
    con.execute("DELETE FROM risk_snapshot WHERE run_id LIKE 'week8_%'")
    if snapshots.empty:
        return
    con.register("_week8_risk", snapshots)
    con.execute(
        """
        INSERT INTO risk_snapshot
        SELECT run_id, asof_date, ex_ante_vol, var_95, var_99, es_95, es_99,
               gross_exposure, net_exposure, turnover_1m, max_drawdown, beta, tracking_error
        FROM _week8_risk
        """
    )


def run_regime_overlay_pipeline(
    db_path: str | Path,
    regime_config_path: str | Path,
    cost_dir: str | Path = "data/processed/costs_capacity",
    optimized_dir: str | Path = "data/processed/optimized",
    output_dir: str | Path = "data/processed/regime",
    persist: bool = True,
) -> Week8RegimeResult:
    """Run Week 8 conservative regime overlay and write report artifacts."""
    rule_cfg, policy_cfg, raw_cfg = load_regime_config(regime_config_path)
    con = duckdb.connect(str(db_path))
    try:
        prices = _read_prices(con)
        macro = _read_macro(con)
        market = build_market_proxy_from_prices(prices)
        features = attach_macro_features(market, macro)
        regime_timeline = classify_rule_based_regimes(features, rule_cfg)
        policy = build_exposure_policy(regime_timeline, policy_cfg)
        returns_long = read_strategy_return_artifacts(cost_dir, optimized_dir)
        overlay_returns = apply_rule_based_overlay(returns_long, policy, policy_cfg)
        metrics = compute_overlay_metrics(overlay_returns)
        ablation = build_regime_ablation(metrics, policy_cfg)
        acceptance = build_regime_acceptance_summary(ablation)
        snapshots = _risk_snapshots_from_overlay(overlay_returns)
        if persist:
            _persist_risk_snapshots(con, snapshots)
    finally:
        con.close()

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    regime_timeline.to_csv(out / "regime_state_timeline.csv", index=False)
    summarize_regime_states(regime_timeline).to_csv(out / "regime_state_summary.csv", index=False)
    policy.to_csv(out / "regime_exposure_policy.csv", index=False)
    returns_long.to_csv(out / "regime_input_returns_long.csv", index=False)
    overlay_returns.to_csv(out / "regime_overlay_daily_returns.csv", index=False)
    metrics.to_csv(out / "regime_overlay_metrics.csv", index=False)
    build_cumulative_wealth_overlay(overlay_returns).to_csv(out / "regime_overlay_cumulative_wealth.csv", index=False)
    ablation.to_csv(out / "regime_overlay_ablation.csv", index=False)
    acceptance.to_csv(out / "regime_acceptance_summary.csv", index=False)
    build_momentum_crash_filter_report(policy, overlay_returns).to_csv(out / "momentum_crash_filter_report.csv", index=False)
    hmm_disabled_report().to_csv(out / "hmm_diagnostic_report.csv", index=False)
    snapshots.to_csv(out / "regime_risk_snapshots.csv", index=False)
    write_failure_memo(ablation, out / "regime_failure_memo.md")

    return Week8RegimeResult(
        output_dir=str(out),
        regime_rows=len(regime_timeline),
        overlay_return_rows=len(overlay_returns),
        metric_rows=len(metrics),
        ablation_rows=len(ablation),
        acceptance_rows=len(acceptance),
        passed_count=int(acceptance["passed"].sum()) if not acceptance.empty and "passed" in acceptance else 0,
        risk_snapshot_rows=len(snapshots),
    )
