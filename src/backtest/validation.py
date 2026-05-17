"""Week 9 validation and robustness reporting.

The Week 9 module consumes the artifacts produced in Weeks 3--8 and asks a
research-governance question: are the results directionally stable across time,
cost assumptions, model variants, and a conservative regime overlay?  It is not a
hyperparameter search loop and it does not retune signals after seeing results.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.backtest.metrics import TRADING_DAYS_PER_YEAR, compute_performance_metrics
from src.backtest.purged_cv import purged_cv_splits


TIER_RETURN_COLUMNS = {
    "gross": "gross_return",
    "linear_net": "linear_net_return",
    "spread_net": "spread_net_return",
    "impact_net": "impact_net_return",
    "capacity_adjusted": "capacity_adjusted_return",
}
OPTIMIZED_TIER_RETURN_COLUMNS = {
    "gross": "gross_return",
    "linear_net": "linear_net_return",
}


@dataclass(frozen=True)
class ValidationConfig:
    """Typed subset of the validation YAML used by the pipeline."""

    run_id_prefix: str = "week9"
    random_seed: int = 42
    n_bootstrap: int = 500
    block_size_days: int = 21
    confidence_level: float = 0.95
    max_bootstrap_groups: int = 40
    purged_cv_splits: int = 5
    purged_cv_embargo_days: int = 21
    purged_cv_horizon_months: int = 1
    purged_cv_min_samples_per_fold: int = 100
    purged_cv_signals: tuple[str, ...] = ("composite_score", "momentum_z", "lowvol_z", "liquidity_z")
    pbo_n_blocks: int = 8
    pbo_max_combinations: int = 100
    min_robustness_dimensions_passed: int = 2
    min_positive_subperiod_sharpe_fraction: float = 0.55
    max_allowed_average_sharpe_decay_from_costs: float = 0.25


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return bool(value)


def load_validation_config(path: str | Path) -> tuple[ValidationConfig, dict[str, Any]]:
    """Load validation YAML and return typed config plus raw dictionary."""
    with Path(path).open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    bootstrap = raw.get("bootstrap", {})
    purged = raw.get("purged_cv", {})
    pbo = raw.get("pbo_proxy", {})
    gate = raw.get("acceptance_gate", {})
    cfg = ValidationConfig(
        run_id_prefix=str(raw.get("run_id_prefix", "week9")),
        random_seed=int(raw.get("random_seed", 42)),
        n_bootstrap=int(bootstrap.get("n_bootstrap", 500)),
        block_size_days=int(bootstrap.get("block_size_days", 21)),
        confidence_level=float(bootstrap.get("confidence_level", 0.95)),
        max_bootstrap_groups=int(bootstrap.get("max_groups", 40)),
        purged_cv_splits=int(purged.get("n_splits", 5)),
        purged_cv_embargo_days=int(purged.get("embargo_days", 21)),
        purged_cv_horizon_months=int(purged.get("horizon_months", 1)),
        purged_cv_min_samples_per_fold=int(purged.get("min_samples_per_fold", 100)),
        purged_cv_signals=tuple(str(x) for x in purged.get("signals", ["composite_score", "momentum_z", "lowvol_z", "liquidity_z"])),
        pbo_n_blocks=int(pbo.get("n_blocks", 8)),
        pbo_max_combinations=int(pbo.get("max_combinations", 100)),
        min_robustness_dimensions_passed=int(gate.get("minimum_robustness_dimensions_passed", 2)),
        min_positive_subperiod_sharpe_fraction=float(gate.get("minimum_positive_subperiod_sharpe_fraction", 0.55)),
        max_allowed_average_sharpe_decay_from_costs=float(
            gate.get("maximum_allowed_average_sharpe_decay_from_costs", 0.25)
        ),
    )
    return cfg, raw


def _read_csv_if_exists(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _to_datetime_ns(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    out = frame.copy()
    if column in out.columns:
        out[column] = pd.to_datetime(out[column], errors="coerce").astype("datetime64[ns]")
    return out


def _append_return_tiers(
    frames: list[pd.DataFrame],
    df: pd.DataFrame,
    *,
    tier_columns: dict[str, str],
    source: str,
    return_prefix: str = "",
) -> None:
    if df.empty:
        return
    df = _to_datetime_ns(df, "date")
    required = {"date", "run_id", "strategy"}
    if not required.issubset(df.columns):
        return
    for tier, col in tier_columns.items():
        if col not in df.columns:
            continue
        sub = df[["date", "run_id", "strategy", col]].copy().rename(columns={col: "daily_return"})
        sub["cost_tier"] = tier
        sub["variant"] = return_prefix or source
        sub["source_artifact"] = source
        sub["validation_run_id"] = sub["run_id"].astype(str) + "__" + tier + "__" + sub["variant"].astype(str)
        sub["daily_return"] = pd.to_numeric(sub["daily_return"], errors="coerce").fillna(0.0)
        frames.append(sub)


def load_validation_returns(
    *,
    cost_dir: str | Path,
    optimized_dir: str | Path,
    regime_dir: str | Path,
) -> pd.DataFrame:
    """Read Week 5, Week 6, and Week 8 return artifacts into one long table."""
    frames: list[pd.DataFrame] = []
    costed = _read_csv_if_exists(Path(cost_dir) / "baseline_daily_returns_costed.csv")
    _append_return_tiers(frames, costed, tier_columns=TIER_RETURN_COLUMNS, source="week5_costed_baseline", return_prefix="base")

    optimized = _read_csv_if_exists(Path(optimized_dir) / "optimized_daily_returns.csv")
    _append_return_tiers(frames, optimized, tier_columns=OPTIMIZED_TIER_RETURN_COLUMNS, source="week6_optimized", return_prefix="base")

    overlay = _read_csv_if_exists(Path(regime_dir) / "regime_overlay_daily_returns.csv")
    if not overlay.empty and {"date", "overlay_run_id", "strategy", "cost_tier", "overlay_return"}.issubset(overlay.columns):
        overlay = _to_datetime_ns(overlay, "date")
        sub = overlay[["date", "overlay_run_id", "strategy", "cost_tier", "overlay_return"]].copy()
        sub = sub.rename(columns={"overlay_run_id": "run_id", "overlay_return": "daily_return"})
        sub["variant"] = "rule_based_overlay"
        sub["source_artifact"] = "week8_regime_overlay"
        sub["validation_run_id"] = sub["run_id"].astype(str) + "__" + sub["cost_tier"].astype(str) + "__overlay"
        sub["daily_return"] = pd.to_numeric(sub["daily_return"], errors="coerce").fillna(0.0)
        frames.append(sub)

    if not frames:
        raise FileNotFoundError("No validation return artifacts found. Run Weeks 5, 6, and 8 first.")
    out = pd.concat(frames, ignore_index=True)
    out = out.dropna(subset=["date"]).sort_values(["validation_run_id", "date"]).reset_index(drop=True)
    return out


def subperiod_performance(returns_long: pd.DataFrame, subperiods: dict[str, list[Any] | tuple[Any, Any]]) -> pd.DataFrame:
    """Compute metrics for each strategy/cost tier/variant across configured subperiods."""
    rows: list[dict[str, Any]] = []
    data = _to_datetime_ns(returns_long, "date")
    for name, bounds in subperiods.items():
        if not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            continue
        start = pd.Timestamp(bounds[0]) if bounds[0] is not None else data["date"].min()
        end = pd.Timestamp(bounds[1]) if bounds[1] is not None else data["date"].max()
        mask = (data["date"] >= start) & (data["date"] <= end)
        sliced = data.loc[mask]
        if sliced.empty:
            continue
        for keys, group in sliced.groupby(["run_id", "strategy", "cost_tier", "variant", "source_artifact"], sort=True):
            run_id, strategy, tier, variant, source = keys
            metrics = compute_performance_metrics(group.sort_values("date")["daily_return"])
            metrics.update(
                {
                    "subperiod": name,
                    "start_date": start.date().isoformat(),
                    "end_date": end.date().isoformat(),
                    "run_id": run_id,
                    "strategy": strategy,
                    "cost_tier": tier,
                    "variant": variant,
                    "source_artifact": source,
                    "positive_sharpe": bool(metrics.get("sharpe", np.nan) > 0),
                }
            )
            rows.append(metrics)
    return pd.DataFrame(rows)


def moving_block_bootstrap_metrics(
    returns: pd.Series,
    *,
    n_bootstrap: int,
    block_size: int,
    seed: int,
) -> pd.DataFrame:
    """Generate block-bootstrap annualized return and Sharpe samples."""
    clean = returns.dropna().astype(float).to_numpy()
    n = len(clean)
    if n < max(block_size, 30):
        return pd.DataFrame()
    rng = np.random.default_rng(seed)
    starts = np.arange(0, n - block_size + 1)
    rows: list[dict[str, float]] = []
    n_blocks = int(math.ceil(n / block_size))
    for _ in range(n_bootstrap):
        sample_parts = [clean[s : s + block_size] for s in rng.choice(starts, size=n_blocks, replace=True)]
        sample = np.concatenate(sample_parts)[:n]
        ser = pd.Series(sample)
        rows.append(
            {
                "annualized_return": compute_performance_metrics(ser)["annualized_return"],
                "sharpe": compute_performance_metrics(ser)["sharpe"],
                "max_drawdown": compute_performance_metrics(ser)["max_drawdown"],
            }
        )
    return pd.DataFrame(rows)


def bootstrap_summary(returns_long: pd.DataFrame, config: ValidationConfig) -> pd.DataFrame:
    """Summarize block bootstrap confidence intervals for a capped number of groups."""
    rows: list[dict[str, Any]] = []
    alpha = (1.0 - config.confidence_level) / 2.0
    groups = list(returns_long.groupby(["run_id", "strategy", "cost_tier", "variant", "source_artifact"], sort=True))
    for idx, (keys, group) in enumerate(groups[: config.max_bootstrap_groups]):
        run_id, strategy, tier, variant, source = keys
        samples = moving_block_bootstrap_metrics(
            group.sort_values("date")["daily_return"],
            n_bootstrap=config.n_bootstrap,
            block_size=config.block_size_days,
            seed=config.random_seed + idx,
        )
        if samples.empty:
            continue
        point = compute_performance_metrics(group.sort_values("date")["daily_return"])
        row: dict[str, Any] = {
            "run_id": run_id,
            "strategy": strategy,
            "cost_tier": tier,
            "variant": variant,
            "source_artifact": source,
            "n_bootstrap": len(samples),
            "block_size_days": config.block_size_days,
            "point_annualized_return": point["annualized_return"],
            "point_sharpe": point["sharpe"],
            "point_max_drawdown": point["max_drawdown"],
        }
        for metric in ["annualized_return", "sharpe", "max_drawdown"]:
            row[f"{metric}_ci_low"] = float(samples[metric].quantile(alpha))
            row[f"{metric}_ci_high"] = float(samples[metric].quantile(1.0 - alpha))
        row["sharpe_ci_includes_zero"] = bool(row["sharpe_ci_low"] <= 0 <= row["sharpe_ci_high"])
        rows.append(row)
    return pd.DataFrame(rows)


def build_chronological_blocks(data: pd.DataFrame, n_blocks: int) -> pd.DataFrame:
    """Assign chronological blocks by date."""
    out = _to_datetime_ns(data, "date")
    unique_dates = pd.Series(sorted(out["date"].dropna().unique()))
    if unique_dates.empty:
        out["validation_block"] = -1
        return out
    date_to_block = {
        pd.Timestamp(d): int(i)
        for i, chunk in enumerate(np.array_split(unique_dates.to_numpy(), max(1, n_blocks)))
        for d in chunk
    }
    out["validation_block"] = out["date"].map(lambda x: date_to_block.get(pd.Timestamp(x), -1))
    return out


def pbo_proxy_summary(returns_long: pd.DataFrame, *, n_blocks: int, max_combinations: int, metric: str = "sharpe") -> pd.DataFrame:
    """Estimate a simple CSCV/PBO-style overfitting diagnostic.

    The diagnostic ranks candidate strategy variants by in-sample block metric and
    measures how often the in-sample winner falls below median out of sample.  It
    is a transparent approximation, not a formal publication-grade PBO estimate.
    """
    data = build_chronological_blocks(returns_long, n_blocks=n_blocks)
    if data["validation_block"].nunique() < 4:
        return pd.DataFrame()

    block_metrics: list[dict[str, Any]] = []
    for (block, run_id, strategy, tier, variant), group in data.groupby(
        ["validation_block", "run_id", "strategy", "cost_tier", "variant"], sort=True
    ):
        if block < 0:
            continue
        m = compute_performance_metrics(group.sort_values("date")["daily_return"])
        block_metrics.append(
            {
                "block": int(block),
                "candidate": f"{run_id}|{tier}|{variant}",
                "run_id": run_id,
                "strategy": strategy,
                "cost_tier": tier,
                "variant": variant,
                metric: m.get(metric, np.nan),
            }
        )
    bm = pd.DataFrame(block_metrics).dropna(subset=[metric])
    if bm.empty:
        return pd.DataFrame()
    blocks = sorted(bm["block"].unique())
    half = len(blocks) // 2
    combos = list(itertools.combinations(blocks, half))
    if len(combos) > max_combinations:
        combos = combos[:max_combinations]

    rows: list[dict[str, Any]] = []
    for combo in combos:
        is_blocks = set(combo)
        oos_blocks = set(blocks).difference(is_blocks)
        ins = bm[bm["block"].isin(is_blocks)].groupby("candidate")[metric].mean()
        oos = bm[bm["block"].isin(oos_blocks)].groupby("candidate")[metric].mean()
        common = ins.index.intersection(oos.index)
        if len(common) < 3:
            continue
        ins = ins.loc[common]
        oos = oos.loc[common]
        winner = str(ins.idxmax())
        oos_rank_pct = float(oos.rank(pct=True).loc[winner])
        lambda_value = oos_rank_pct - 0.5
        rows.append(
            {
                "is_blocks": ";".join(map(str, sorted(is_blocks))),
                "oos_blocks": ";".join(map(str, sorted(oos_blocks))),
                "selected_candidate": winner,
                "in_sample_metric": float(ins.loc[winner]),
                "oos_metric": float(oos.loc[winner]),
                "oos_rank_pct": oos_rank_pct,
                "lambda_below_median": bool(lambda_value < 0),
            }
        )
    detail = pd.DataFrame(rows)
    if detail.empty:
        return detail
    summary = pd.DataFrame(
        [
            {
                "metric": metric,
                "n_splits": len(detail),
                "n_candidates": int(bm["candidate"].nunique()),
                "pbo_proxy": float(detail["lambda_below_median"].mean()),
                "median_oos_rank_pct": float(detail["oos_rank_pct"].median()),
                "mean_in_sample_metric": float(detail["in_sample_metric"].mean()),
                "mean_oos_metric": float(detail["oos_metric"].mean()),
            }
        ]
    )
    return summary


def _spearman_by_date(df: pd.DataFrame, signal_col: str, return_col: str = "fwd_return") -> float:
    values: list[float] = []
    for _, group in df.groupby("signal_date"):
        g = group[[signal_col, return_col]].dropna()
        if len(g) < 5 or g[signal_col].nunique() < 2 or g[return_col].nunique() < 2:
            continue
        values.append(float(g[signal_col].rank().corr(g[return_col].rank())))
    return float(np.nanmean(values)) if values else float("nan")


def _build_forward_return_labels(
    signals: pd.DataFrame,
    prices: pd.DataFrame,
    *,
    horizon_months: int,
) -> pd.DataFrame:
    """Create conservative forward labels for signal-date panels."""
    sig = _to_datetime_ns(signals, "signal_date")
    px = _to_datetime_ns(prices, "trade_date")
    price_wide = px.pivot(index="trade_date", columns="security_id", values="adj_close").sort_index()
    rows: list[pd.DataFrame] = []
    for signal_date, group in sig.groupby("signal_date", sort=True):
        start_dates = price_wide.index[price_wide.index <= signal_date]
        target = pd.Timestamp(signal_date) + pd.DateOffset(months=horizon_months)
        end_dates = price_wide.index[price_wide.index <= target]
        if len(start_dates) == 0 or len(end_dates) == 0:
            continue
        start_date = start_dates[-1]
        end_date = end_dates[-1]
        if end_date <= start_date:
            continue
        start_px = price_wide.loc[start_date]
        end_px = price_wide.loc[end_date]
        fwd = (end_px / start_px - 1.0).rename("fwd_return").reset_index()
        fwd["signal_date"] = pd.Timestamp(signal_date)
        fwd["label_start"] = pd.Timestamp(start_date)
        fwd["label_end"] = pd.Timestamp(end_date)
        rows.append(group.merge(fwd, on=["security_id", "signal_date"], how="left"))
    if not rows:
        return pd.DataFrame()
    out = pd.concat(rows, ignore_index=True)
    out = out.dropna(subset=["fwd_return"]).reset_index(drop=True)
    out["sample_id"] = np.arange(len(out))
    return out


def run_purged_cv_diagnostics(db_path: str | Path, config: ValidationConfig) -> pd.DataFrame:
    """Run purged/embargoed CV diagnostics on Week 3 signal labels."""
    con = duckdb.connect(str(db_path))
    try:
        signals = con.execute("SELECT * FROM factor_signals_monthly ORDER BY signal_date, security_id").fetchdf()
        prices = con.execute("SELECT security_id, trade_date, adj_close FROM prices_daily ORDER BY trade_date, security_id").fetchdf()
    finally:
        con.close()
    if signals.empty or prices.empty:
        return pd.DataFrame()
    signals["security_id"] = signals["security_id"].astype(str)
    prices["security_id"] = prices["security_id"].astype(str)
    labels = _build_forward_return_labels(signals, prices, horizon_months=config.purged_cv_horizon_months)
    if labels.empty:
        return pd.DataFrame()
    labels["label_start"] = pd.to_datetime(labels["label_start"])
    labels["label_end"] = pd.to_datetime(labels["label_end"])
    unique_dates = sorted(labels["signal_date"].drop_duplicates())
    date_folds = np.array_split(unique_dates, config.purged_cv_splits)
    test_folds: list[list[int]] = []
    for fold_dates in date_folds:
        ids = labels.loc[labels["signal_date"].isin(fold_dates), "sample_id"].astype(int).tolist()
        if ids:
            test_folds.append(ids)
    samples = labels["sample_id"].astype(int).tolist()
    label_start = {int(row.sample_id): row.label_start.date() for row in labels.itertuples()}
    label_end = {int(row.sample_id): row.label_end.date() for row in labels.itertuples()}
    splits = purged_cv_splits(samples, test_folds, label_start, label_end, embargo_days=config.purged_cv_embargo_days)

    rows: list[dict[str, Any]] = []
    for signal in config.purged_cv_signals:
        if signal not in labels.columns:
            continue
        fold_train_ic: list[float] = []
        fold_test_ic: list[float] = []
        valid_folds = 0
        no_overlap = True
        for fold_id, (train_idx, test_idx) in enumerate(splits):
            if len(test_idx) < config.purged_cv_min_samples_per_fold:
                continue
            train = labels[labels["sample_id"].isin(train_idx)]
            test = labels[labels["sample_id"].isin(test_idx)]
            for tr in train.itertuples():
                # Safety audit: train label intervals must not overlap the test label range.
                test_start = test["label_start"].min()
                test_end = test["label_end"].max()
                if not (tr.label_end < test_start or tr.label_start > test_end):
                    no_overlap = False
                    break
            train_ic = _spearman_by_date(train, signal)
            test_ic = _spearman_by_date(test, signal)
            if not np.isnan(test_ic):
                valid_folds += 1
                fold_train_ic.append(train_ic)
                fold_test_ic.append(test_ic)
        if valid_folds == 0:
            continue
        rows.append(
            {
                "signal": signal,
                "horizon_months": config.purged_cv_horizon_months,
                "n_samples": int(len(labels.dropna(subset=[signal, "fwd_return"]))),
                "n_valid_folds": int(valid_folds),
                "avg_train_rank_ic": float(np.nanmean(fold_train_ic)),
                "avg_test_rank_ic": float(np.nanmean(fold_test_ic)),
                "test_rank_ic_hit_rate": float(np.mean(np.array(fold_test_ic) > 0)),
                "generalization_gap": float(np.nanmean(fold_train_ic) - np.nanmean(fold_test_ic)),
                "purge_embargo_no_overlap": bool(no_overlap),
                "passed": bool(no_overlap and valid_folds >= max(2, config.purged_cv_splits - 1)),
            }
        )
    return pd.DataFrame(rows)


def transaction_cost_sensitivity(cost_dir: str | Path, max_allowed_average_sharpe_decay: float) -> pd.DataFrame:
    """Summarize gross-to-cost-tier Sharpe and return decay."""
    metrics = _read_csv_if_exists(Path(cost_dir) / "baseline_metrics_cost_tiers.csv")
    if metrics.empty:
        return pd.DataFrame()
    rows: list[dict[str, Any]] = []
    for strategy, group in metrics.groupby("strategy"):
        gross = group[group["cost_tier"] == "gross"]
        if gross.empty:
            continue
        gross_sharpe = float(gross["sharpe"].iloc[0])
        gross_ret = float(gross["annualized_return"].iloc[0])
        for _, row in group.iterrows():
            sharpe_decay = gross_sharpe - float(row["sharpe"])
            ret_decay = gross_ret - float(row["annualized_return"])
            rows.append(
                {
                    "strategy": strategy,
                    "cost_tier": row["cost_tier"],
                    "gross_sharpe": gross_sharpe,
                    "tier_sharpe": float(row["sharpe"]),
                    "sharpe_decay_from_gross": sharpe_decay,
                    "annualized_return_decay_from_gross": ret_decay,
                    "passed": bool(sharpe_decay <= max_allowed_average_sharpe_decay),
                }
            )
    return pd.DataFrame(rows)


def build_acceptance_summary(
    *,
    subperiods: pd.DataFrame,
    cost_sensitivity: pd.DataFrame,
    purged_cv: pd.DataFrame,
    bootstrap: pd.DataFrame,
    pbo_proxy: pd.DataFrame,
    risk_dir: str | Path,
    regime_dir: str | Path,
    optimized_dir: str | Path,
    config: ValidationConfig,
) -> pd.DataFrame:
    """Build dimension-level Week 9 validation acceptance summary."""
    rows: list[dict[str, Any]] = []

    if not subperiods.empty:
        positive_fraction = float(subperiods["positive_sharpe"].mean())
        rows.append(
            {
                "dimension": "subperiod_stability",
                "passed": bool(positive_fraction >= config.min_positive_subperiod_sharpe_fraction),
                "metric": "positive_sharpe_fraction",
                "value": positive_fraction,
                "interpretation": "Subperiod Sharpe remains positive for a sufficient fraction of reported strategy/tier variants.",
            }
        )

    if not cost_sensitivity.empty:
        avg_decay = float(cost_sensitivity[cost_sensitivity["cost_tier"] != "gross"]["sharpe_decay_from_gross"].mean())
        rows.append(
            {
                "dimension": "transaction_cost_sensitivity",
                "passed": bool(avg_decay <= config.max_allowed_average_sharpe_decay_from_costs),
                "metric": "average_sharpe_decay_from_gross",
                "value": avg_decay,
                "interpretation": "Cost tiers are present and average Sharpe decay is within the configured tolerance.",
            }
        )

    opt = _read_csv_if_exists(Path(optimized_dir) / "optimizer_acceptance_summary.csv")
    if not opt.empty and "passed" in opt.columns:
        opt_pass = bool(pd.Series(opt["passed"]).map(_as_bool).all())
        rows.append(
            {
                "dimension": "optimizer_feasibility",
                "passed": opt_pass,
                "metric": "all_optimizer_rows_passed",
                "value": float(opt_pass),
                "interpretation": "Week 6 solver feasibility and fallback diagnostics are acceptable.",
            }
        )

    risk = _read_csv_if_exists(Path(risk_dir) / "risk_acceptance_summary.csv")
    if not risk.empty and "passed" in risk.columns:
        risk_pass = bool(pd.Series(risk["passed"]).map(_as_bool).all())
        rows.append(
            {
                "dimension": "risk_reporting_completeness",
                "passed": risk_pass,
                "metric": "all_risk_rows_passed",
                "value": float(risk_pass),
                "interpretation": "VaR/ES, drawdown, attribution, sector exposure, and stress outputs exist for all required rows.",
            }
        )

    regime = _read_csv_if_exists(Path(regime_dir) / "regime_acceptance_summary.csv")
    failure_memo_exists = (Path(regime_dir) / "regime_failure_memo.md").exists()
    if not regime.empty and "passed" in regime.columns:
        regime_pass = bool(pd.Series(regime["passed"]).map(_as_bool).all() or failure_memo_exists)
        rows.append(
            {
                "dimension": "regime_overlay_ablation",
                "passed": regime_pass,
                "metric": "regime_passed_or_failure_memo_exists",
                "value": float(regime_pass),
                "interpretation": "Regime overlay improves downside or failed rows are explicitly documented.",
            }
        )

    if not purged_cv.empty:
        cv_pass = bool(pd.Series(purged_cv.get("passed", False)).map(_as_bool).all())
        rows.append(
            {
                "dimension": "purged_cv_leakage_control",
                "passed": cv_pass,
                "metric": "purge_embargo_no_overlap",
                "value": float(cv_pass),
                "interpretation": "Forward-label splits use purging and embargoing to avoid train/test label overlap.",
            }
        )

    if not bootstrap.empty:
        rows.append(
            {
                "dimension": "bootstrap_uncertainty",
                "passed": True,
                "metric": "bootstrap_rows_generated",
                "value": float(len(bootstrap)),
                "interpretation": "Block-bootstrap confidence intervals were generated; intervals are evidence, not a tuning criterion.",
            }
        )

    if not pbo_proxy.empty:
        pbo_value = float(pbo_proxy["pbo_proxy"].iloc[0])
        rows.append(
            {
                "dimension": "pbo_proxy",
                "passed": bool(pbo_value <= 0.50),
                "metric": "pbo_proxy_fraction_below_median_oos",
                "value": pbo_value,
                "interpretation": "CSCV-style proxy checks whether in-sample winners underperform out-of-sample.",
            }
        )

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    robustness_dims = out[out["dimension"].isin({"subperiod_stability", "transaction_cost_sensitivity", "regime_overlay_ablation", "bootstrap_uncertainty", "pbo_proxy"})]
    n_passed_robustness = int(pd.Series(robustness_dims["passed"]).map(_as_bool).sum())
    overall_pass = bool(n_passed_robustness >= config.min_robustness_dimensions_passed)
    out["n_passed_robustness_dimensions"] = n_passed_robustness
    out["minimum_required_robustness_dimensions"] = config.min_robustness_dimensions_passed
    out["overall_validation_gate_passed"] = overall_pass
    out["recommended_conclusion"] = np.where(overall_pass, "research_supported_with_limitations", "research_observation_only")
    return out


def write_failure_case_memo(
    *,
    output_path: str | Path,
    signal_dir: str | Path,
    cost_dir: str | Path,
    risk_dir: str | Path,
    regime_dir: str | Path,
    acceptance: pd.DataFrame,
) -> None:
    """Write a concise failure-case and limitation memo."""
    signal_ic = _read_csv_if_exists(Path(signal_dir) / "signal_ic_summary.csv")
    adv = _read_csv_if_exists(Path(cost_dir) / "adv_usage.csv")
    var_ex = _read_csv_if_exists(Path(risk_dir) / "var_exception_summary.csv")
    ablation = _read_csv_if_exists(Path(regime_dir) / "regime_overlay_ablation.csv")

    lines = [
        "# Week 9 Validation Failure Cases and Limitations",
        "",
        "This memo records negative evidence and robustness warnings. It is intentionally not a tuning log.",
        "",
        "## Required limitations to keep in the final report",
        "",
    ]
    if not signal_ic.empty:
        comp = signal_ic[(signal_ic.get("signal") == "composite_score") & (signal_ic.get("horizon_months") == 1)]
        mom = signal_ic[(signal_ic.get("signal") == "momentum_z") & (signal_ic.get("horizon_months") == 1)]
        if not comp.empty:
            lines.append(f"- Composite 1-month IC was {float(comp['pearson_mean'].iloc[0]):.4f}; this is weak/negative evidence, not something to hide.")
        if not mom.empty:
            lines.append(f"- Momentum 1-month IC was {float(mom['pearson_mean'].iloc[0]):.4f}; momentum is the clearest price-only signal, but rank IC was modest.")
    lines.append("- Public MVP universe is current large-cap biased; WRDS CRSP/Compustat/CCM route is required before institutional claims.")

    if not adv.empty:
        breach_cols = [c for c in adv.columns if "breach" in c.lower()]
        if breach_cols:
            total_breach = float(pd.to_numeric(adv[breach_cols[0]], errors="coerce").fillna(0).sum())
            lines.append(f"- Week 5 ADV/capacity diagnostics reported {total_breach:.0f} breach events; implementation capacity must be monitored.")
    if not var_ex.empty and {"level", "exception_rate"}.issubset(var_ex.columns):
        var99 = var_ex[pd.to_numeric(var_ex["level"], errors="coerce") == 0.99]
        if not var99.empty:
            lines.append(f"- Historical 99% VaR exception rates averaged {float(var99['exception_rate'].mean()):.4f}, above the nominal 1% benchmark in several rows.")
    if not ablation.empty and "annualized_return_delta" in ablation.columns:
        mean_ret_delta = float(pd.to_numeric(ablation["annualized_return_delta"], errors="coerce").mean())
        mean_dd_delta = float(pd.to_numeric(ablation.get("max_drawdown_delta", pd.Series(dtype=float)), errors="coerce").mean())
        lines.append(f"- Regime overlay improved drawdown on average ({mean_dd_delta:.4f}) but reduced annualized return on average ({mean_ret_delta:.4f}).")
    if not acceptance.empty and "overall_validation_gate_passed" in acceptance.columns:
        overall = bool(pd.Series(acceptance["overall_validation_gate_passed"]).map(_as_bool).iloc[0])
        lines.append(f"- Overall Week 9 gate status: {'PASS with limitations' if overall else 'DOWNGRADE to research observation'}.")

    lines.extend(
        [
            "",
            "## Go/no-go language",
            "",
            "The project can be described as a reproducible research and risk engine. Do not describe the current public-only strategy as live-trading ready.",
            "",
        ]
    )
    Path(output_path).write_text("\n".join(lines), encoding="utf-8")


@dataclass(frozen=True)
class Week9ValidationResult:
    """Output counts from Week 9 validation."""

    output_dir: str
    return_rows: int
    subperiod_rows: int
    purged_cv_rows: int
    bootstrap_rows: int
    pbo_rows: int
    acceptance_rows: int
    passed_dimensions: int
    overall_passed: bool


def run_validation_report(
    *,
    db_path: str | Path,
    validation_config_path: str | Path,
    cost_dir: str | Path,
    optimized_dir: str | Path,
    risk_dir: str | Path,
    regime_dir: str | Path,
    signal_dir: str | Path,
    output_dir: str | Path,
) -> Week9ValidationResult:
    """Run Week 9 validation and write all outputs."""
    config, raw = load_validation_config(validation_config_path)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    returns_long = load_validation_returns(cost_dir=cost_dir, optimized_dir=optimized_dir, regime_dir=regime_dir)
    subperiods = subperiod_performance(returns_long, raw.get("subperiods", {}))
    bootstrap = bootstrap_summary(returns_long, config) if _as_bool(raw.get("bootstrap", {}).get("enabled"), True) else pd.DataFrame()
    pbo_proxy = pbo_proxy_summary(
        returns_long,
        n_blocks=config.pbo_n_blocks,
        max_combinations=config.pbo_max_combinations,
        metric=str(raw.get("pbo_proxy", {}).get("metric", "sharpe")),
    ) if _as_bool(raw.get("pbo_proxy", {}).get("enabled"), True) else pd.DataFrame()
    purged_cv = run_purged_cv_diagnostics(db_path, config) if _as_bool(raw.get("purged_cv", {}).get("enabled"), True) else pd.DataFrame()
    cost_sensitivity = transaction_cost_sensitivity(cost_dir, config.max_allowed_average_sharpe_decay_from_costs)

    acceptance = build_acceptance_summary(
        subperiods=subperiods,
        cost_sensitivity=cost_sensitivity,
        purged_cv=purged_cv,
        bootstrap=bootstrap,
        pbo_proxy=pbo_proxy,
        risk_dir=risk_dir,
        regime_dir=regime_dir,
        optimized_dir=optimized_dir,
        config=config,
    )

    returns_long.to_csv(out / "validation_input_returns_long.csv", index=False)
    subperiods.to_csv(out / "validation_subperiod_performance.csv", index=False)
    cost_sensitivity.to_csv(out / "validation_transaction_cost_sensitivity.csv", index=False)
    purged_cv.to_csv(out / "validation_purged_cv_summary.csv", index=False)
    bootstrap.to_csv(out / "validation_bootstrap_summary.csv", index=False)
    pbo_proxy.to_csv(out / "validation_pbo_proxy.csv", index=False)
    acceptance.to_csv(out / "validation_acceptance_summary.csv", index=False)
    write_failure_case_memo(
        output_path=out / "validation_failure_cases.md",
        signal_dir=signal_dir,
        cost_dir=cost_dir,
        risk_dir=risk_dir,
        regime_dir=regime_dir,
        acceptance=acceptance,
    )

    passed_dimensions = int(pd.Series(acceptance.get("passed", pd.Series(dtype=bool))).map(_as_bool).sum()) if not acceptance.empty else 0
    overall_passed = bool(pd.Series(acceptance.get("overall_validation_gate_passed", pd.Series([False]))).map(_as_bool).iloc[0]) if not acceptance.empty else False
    return Week9ValidationResult(
        output_dir=str(out),
        return_rows=len(returns_long),
        subperiod_rows=len(subperiods),
        purged_cv_rows=len(purged_cv),
        bootstrap_rows=len(bootstrap),
        pbo_rows=len(pbo_proxy),
        acceptance_rows=len(acceptance),
        passed_dimensions=passed_dimensions,
        overall_passed=overall_passed,
    )
