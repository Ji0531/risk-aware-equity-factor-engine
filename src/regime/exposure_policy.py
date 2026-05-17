"""Exposure scaling policy and ablation utilities for Week 8 regime overlay."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from src.backtest.metrics import compute_performance_metrics, cumulative_returns, max_drawdown
from src.risk.var_es import historical_es, historical_var
from src.regime.time_utils import normalize_datetime64ns_column


@dataclass(frozen=True)
class ExposurePolicyConfig:
    """Parameters controlling conservative exposure scaling."""

    exposure_scale_normal: float = 1.00
    exposure_scale_elevated: float = 0.85
    exposure_scale_stress: float = 0.70
    exposure_scale_momentum_crash: float = 0.50
    turnover_gate_normal: float = 1.00
    turnover_gate_elevated: float = 0.75
    turnover_gate_stress: float = 0.50
    rebalance_threshold_normal: float = 1.00
    rebalance_threshold_elevated: float = 1.50
    rebalance_threshold_stress: float = 2.00
    scale_change_cost_bps: float = 2.0
    max_turnover_increase_allowed: float = 0.05
    allowed_sharpe_decay: float = 0.10
    require_downside_improvement: bool = True


def build_exposure_policy(regime_timeline: pd.DataFrame, config: ExposurePolicyConfig | None = None) -> pd.DataFrame:
    """Map regime states to exposure scale and trading policy parameters."""
    cfg = config or ExposurePolicyConfig()
    if regime_timeline.empty:
        raise ValueError("regime_timeline is empty")
    df = normalize_datetime64ns_column(regime_timeline, "date").sort_values("date")

    state = df["regime_state"].astype(str)
    exposure = pd.Series(cfg.exposure_scale_normal, index=df.index, dtype=float)
    exposure.loc[state == "elevated_risk"] = cfg.exposure_scale_elevated
    exposure.loc[state == "stress"] = cfg.exposure_scale_stress
    exposure.loc[state == "momentum_crash_risk"] = cfg.exposure_scale_stress

    turnover = pd.Series(cfg.turnover_gate_normal, index=df.index, dtype=float)
    turnover.loc[state == "elevated_risk"] = cfg.turnover_gate_elevated
    turnover.loc[state.isin(["stress", "momentum_crash_risk"])] = cfg.turnover_gate_stress

    threshold = pd.Series(cfg.rebalance_threshold_normal, index=df.index, dtype=float)
    threshold.loc[state == "elevated_risk"] = cfg.rebalance_threshold_elevated
    threshold.loc[state.isin(["stress", "momentum_crash_risk"])] = cfg.rebalance_threshold_stress

    out = df[["date", "regime_state", "stress_score", "elevated_score", "momentum_crash_filter_active"]].copy()
    out["exposure_scale"] = exposure
    out["turnover_gate_multiplier"] = turnover
    out["rebalance_threshold_multiplier"] = threshold
    out["source"] = "rule_based_prior_features"
    return out


def _tier_return_column_map() -> dict[str, str]:
    return {
        "gross": "gross_return",
        "linear_net": "linear_net_return",
        "spread_net": "spread_net_return",
        "impact_net": "impact_net_return",
        "capacity_adjusted": "capacity_adjusted_return",
    }


def returns_artifacts_to_long(
    baseline_costed: pd.DataFrame | None = None,
    optimized_daily: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Convert Week 5 and Week 6 return artifacts into a common long table."""
    frames: list[pd.DataFrame] = []
    tier_cols = _tier_return_column_map()
    if baseline_costed is not None and not baseline_costed.empty:
        df = normalize_datetime64ns_column(baseline_costed, "date")
        for tier, col in tier_cols.items():
            if col not in df.columns:
                continue
            sub = df[["date", "run_id", "strategy", col]].copy()
            sub = sub.rename(columns={col: "base_return", "run_id": "base_run_id"})
            sub["cost_tier"] = tier
            sub["source_artifact"] = "week5_costed_baseline"
            frames.append(sub)
    if optimized_daily is not None and not optimized_daily.empty:
        df = normalize_datetime64ns_column(optimized_daily, "date")
        for tier, col in {"gross": "gross_return", "linear_net": "linear_net_return"}.items():
            if col not in df.columns:
                continue
            sub = df[["date", "run_id", "strategy", col]].copy()
            sub = sub.rename(columns={col: "base_return", "run_id": "base_run_id"})
            sub["cost_tier"] = tier
            sub["source_artifact"] = "week6_optimized"
            frames.append(sub)
    if not frames:
        raise ValueError("No Week 5 or Week 6 return artifacts were found")
    out = pd.concat(frames, ignore_index=True)
    out["base_return"] = pd.to_numeric(out["base_return"], errors="coerce").fillna(0.0)
    out["strategy"] = out["strategy"].astype(str)
    out["cost_tier"] = out["cost_tier"].astype(str)
    out["base_run_id"] = out["base_run_id"].astype(str)
    return out.sort_values(["base_run_id", "cost_tier", "date"]).reset_index(drop=True)


def apply_rule_based_overlay(
    returns_long: pd.DataFrame,
    exposure_policy: pd.DataFrame,
    config: ExposurePolicyConfig | None = None,
) -> pd.DataFrame:
    """Scale return series by prior-feature regime state and charge scale-change cost."""
    cfg = config or ExposurePolicyConfig()
    if returns_long.empty:
        raise ValueError("returns_long is empty")
    policy = normalize_datetime64ns_column(exposure_policy, "date").sort_values("date")
    cols = [
        "date",
        "regime_state",
        "exposure_scale",
        "turnover_gate_multiplier",
        "rebalance_threshold_multiplier",
        "momentum_crash_filter_active",
    ]
    missing = set(cols).difference(policy.columns)
    if missing:
        raise ValueError(f"exposure_policy is missing columns: {sorted(missing)}")

    df = normalize_datetime64ns_column(returns_long, "date").sort_values("date")
    policy_for_merge = normalize_datetime64ns_column(policy[cols], "date").sort_values("date")
    merged = pd.merge_asof(df, policy_for_merge, on="date", direction="backward")
    merged["regime_state"] = merged["regime_state"].fillna("normal")
    merged["exposure_scale"] = pd.to_numeric(merged["exposure_scale"], errors="coerce").fillna(cfg.exposure_scale_normal)
    merged["momentum_crash_filter_active"] = merged["momentum_crash_filter_active"].fillna(False).astype(bool)
    is_momentum_strategy = merged["strategy"].str.contains("momentum", case=False, na=False)
    momentum_filter = is_momentum_strategy & merged["momentum_crash_filter_active"]
    merged["effective_exposure_scale"] = merged["exposure_scale"]
    merged.loc[momentum_filter, "effective_exposure_scale"] = np.minimum(
        merged.loc[momentum_filter, "effective_exposure_scale"], cfg.exposure_scale_momentum_crash
    )

    merged = merged.sort_values(["base_run_id", "cost_tier", "date"]).reset_index(drop=True)
    merged["previous_effective_exposure_scale"] = merged.groupby(["base_run_id", "cost_tier"])[
        "effective_exposure_scale"
    ].shift(1)
    merged["previous_effective_exposure_scale"] = merged["previous_effective_exposure_scale"].fillna(
        merged["effective_exposure_scale"]
    )
    merged["exposure_scale_change_abs"] = (
        merged["effective_exposure_scale"] - merged["previous_effective_exposure_scale"]
    ).abs()
    merged["overlay_scale_change_cost_return"] = merged["exposure_scale_change_abs"] * cfg.scale_change_cost_bps / 10_000.0
    merged["overlay_return"] = merged["base_return"] * merged["effective_exposure_scale"] - merged[
        "overlay_scale_change_cost_return"
    ]
    merged["overlay_run_id"] = (
        "week8_" + merged["strategy"].astype(str) + "_" + merged["cost_tier"].astype(str) + "_rule_based_overlay"
    )
    return merged.sort_values(["overlay_run_id", "date"]).reset_index(drop=True)


def compute_overlay_metrics(overlay_returns: pd.DataFrame) -> pd.DataFrame:
    """Compute base and overlay performance metrics for each strategy/cost tier."""
    rows: list[dict[str, object]] = []
    for keys, group in overlay_returns.groupby(["base_run_id", "overlay_run_id", "strategy", "cost_tier"], sort=True):
        base_run_id, overlay_run_id, strategy, cost_tier = keys
        ordered = group.sort_values("date")
        for variant, col, run_id in [
            ("base", "base_return", base_run_id),
            ("rule_based_overlay", "overlay_return", overlay_run_id),
        ]:
            row = compute_performance_metrics(ordered[col])
            ret = pd.to_numeric(ordered[col], errors="coerce").dropna()
            row.update(
                {
                    "run_id": run_id,
                    "base_run_id": base_run_id,
                    "strategy": strategy,
                    "cost_tier": cost_tier,
                    "variant": variant,
                    "var_95": historical_var(ret, 0.95) if not ret.empty else np.nan,
                    "es_95": historical_es(ret, 0.95) if not ret.empty else np.nan,
                    "var_99": historical_var(ret, 0.99) if not ret.empty else np.nan,
                    "es_99": historical_es(ret, 0.99) if not ret.empty else np.nan,
                    "avg_effective_exposure_scale": float(ordered["effective_exposure_scale"].mean()),
                    "avg_abs_exposure_scale_change": float(ordered["exposure_scale_change_abs"].mean()),
                    "total_overlay_cost_return": float(ordered["overlay_scale_change_cost_return"].sum()),
                    "stress_days": int(ordered["regime_state"].isin(["stress", "momentum_crash_risk"]).sum()),
                    "momentum_filter_days": int(ordered["momentum_crash_filter_active"].sum()),
                }
            )
            rows.append(row)
    return pd.DataFrame(rows)


def build_regime_ablation(metrics: pd.DataFrame, config: ExposurePolicyConfig | None = None) -> pd.DataFrame:
    """Compare base versus rule-based overlay and compute pass/fail indicators."""
    cfg = config or ExposurePolicyConfig()
    if metrics.empty:
        return pd.DataFrame()
    base = metrics.loc[metrics["variant"] == "base"].copy()
    overlay = metrics.loc[metrics["variant"] == "rule_based_overlay"].copy()
    key = ["base_run_id", "strategy", "cost_tier"]
    comparable_cols = [
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "sortino",
        "max_drawdown",
        "calmar",
        "var_95",
        "es_95",
        "var_99",
        "es_99",
        "avg_abs_exposure_scale_change",
        "avg_effective_exposure_scale",
        "total_overlay_cost_return",
        "stress_days",
        "momentum_filter_days",
    ]
    merged = base[key + comparable_cols].merge(
        overlay[key + comparable_cols + ["run_id"]], on=key, suffixes=("_base", "_overlay"), how="inner"
    )
    if merged.empty:
        return merged
    merged = merged.rename(columns={"run_id": "overlay_run_id"})
    merged["annualized_return_delta"] = merged["annualized_return_overlay"] - merged["annualized_return_base"]
    merged["sharpe_delta"] = merged["sharpe_overlay"] - merged["sharpe_base"]
    # max drawdown is negative, so positive delta means smaller drawdown.
    merged["max_drawdown_delta"] = merged["max_drawdown_overlay"] - merged["max_drawdown_base"]
    merged["es_95_delta"] = merged["es_95_overlay"] - merged["es_95_base"]
    merged["var_95_delta"] = merged["var_95_overlay"] - merged["var_95_base"]
    merged["downside_improved"] = (merged["max_drawdown_delta"] > 0) | (merged["es_95_delta"] < 0) | (
        merged["var_95_delta"] < 0
    )
    merged["turnover_gate_ok"] = merged["avg_abs_exposure_scale_change_overlay"] <= cfg.max_turnover_increase_allowed
    merged["sharpe_decay_ok"] = merged["sharpe_delta"] >= -cfg.allowed_sharpe_decay
    merged["passed"] = merged["turnover_gate_ok"] & merged["sharpe_decay_ok"]
    if cfg.require_downside_improvement:
        merged["passed"] = merged["passed"] & merged["downside_improved"]
    merged["interpretation"] = np.where(
        merged["passed"],
        "overlay improved downside or VaR/ES within turnover/sharpe tolerance",
        "overlay did not clear downside/turnover/sharpe gate; document as failure or research observation",
    )
    return merged


def build_regime_acceptance_summary(ablation: pd.DataFrame) -> pd.DataFrame:
    """Condense ablation rows into acceptance-gate table."""
    if ablation.empty:
        return pd.DataFrame()
    return ablation[
        [
            "base_run_id",
            "overlay_run_id",
            "strategy",
            "cost_tier",
            "downside_improved",
            "turnover_gate_ok",
            "sharpe_decay_ok",
            "passed",
            "interpretation",
        ]
    ].copy()


def write_failure_memo(ablation: pd.DataFrame, path: str | Path) -> None:
    """Write a short Markdown memo describing failed overlay gates."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    failed = ablation.loc[~ablation.get("passed", pd.Series(False, index=ablation.index)).astype(bool)] if not ablation.empty else pd.DataFrame()
    lines = [
        "# Week 8 Regime Overlay Failure / Limitation Memo",
        "",
        "The regime overlay is a conservative risk-control layer, not an alpha timing model.",
        "A failed gate means the overlay should be reported as a research observation rather than deployed as an improvement.",
        "",
    ]
    if failed.empty:
        lines.append("All evaluated strategy/cost-tier rows passed the current downside/turnover/sharpe gate.")
    else:
        lines.append("## Failed rows")
        lines.append("")
        for _, row in failed.iterrows():
            lines.append(
                f"- {row['strategy']} / {row['cost_tier']}: "
                f"sharpe_delta={row.get('sharpe_delta', float('nan')):.4f}, "
                f"max_drawdown_delta={row.get('max_drawdown_delta', float('nan')):.4f}, "
                f"es_95_delta={row.get('es_95_delta', float('nan')):.4f}."
            )
        lines.extend(
            [
                "",
                "## Required interpretation",
                "Do not tune thresholds to flip these rows to pass.  Keep the threshold set pre-registered, report the failure, and evaluate robustness in Week 9.",
            ]
        )
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
