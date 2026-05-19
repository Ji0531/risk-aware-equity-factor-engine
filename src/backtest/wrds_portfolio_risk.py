"""v1.2.0 WRDS portfolio and risk extension.

This module intentionally works from the existing DuckDB tables and local aggregate
artifacts. It does not print or redistribute licensed WRDS rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml


@dataclass(frozen=True)
class StrategySpec:
    name: str
    method: str
    signal: str | None = None


def load_config(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _as_date(value: Any) -> pd.Timestamp | None:
    if value in (None, "", "null"):
        return None
    return pd.Timestamp(value)


def read_wrds_inputs(db_path: str | Path, cfg: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    prefix = cfg.get("universe", {}).get("security_id_prefix", cfg.get("universe", {}).get("security_prefix", "CRSP:%"))
    start = _as_date(cfg.get("universe", {}).get("start_date", cfg.get("universe", {}).get("min_signal_date")))
    end = _as_date(cfg.get("universe", {}).get("end_date"))

    con = duckdb.connect(str(db_path))
    signal_where = "security_id LIKE ?"
    signal_params: list[Any] = [prefix]
    price_where = "security_id LIKE ?"
    price_params: list[Any] = [prefix]
    if start is not None:
        signal_where += " AND signal_date >= ?"
        signal_params.append(start.date())
        price_where += " AND trade_date >= ?"
        price_params.append(start.date())
    if end is not None:
        signal_where += " AND signal_date <= ?"
        signal_params.append(end.date())
        price_where += " AND trade_date <= ?"
        price_params.append(end.date())

    signals = con.execute(
        f"""
        SELECT security_id, signal_date, value_z, momentum_z, quality_z, lowvol_z,
               liquidity_z, composite_score
        FROM factor_signals_monthly
        WHERE {signal_where}
        ORDER BY signal_date, security_id
        """,
        signal_params,
    ).fetchdf()
    prices = con.execute(
        f"""
        SELECT security_id, trade_date, ret_adj, dollar_volume
        FROM prices_daily
        WHERE {price_where}
        ORDER BY trade_date, security_id
        """,
        price_params,
    ).fetchdf()
    con.close()

    if not signals.empty:
        signals["signal_date"] = pd.to_datetime(signals["signal_date"])
    if not prices.empty:
        prices["trade_date"] = pd.to_datetime(prices["trade_date"])
        prices["ret_adj"] = pd.to_numeric(prices["ret_adj"], errors="coerce").fillna(0.0)
        if "dollar_volume" in prices.columns:
            prices["dollar_volume"] = pd.to_numeric(prices["dollar_volume"], errors="coerce")
    return signals, prices


def _project_long_only_with_cap(raw: pd.Series, max_weight: float) -> pd.Series:
    raw = pd.to_numeric(raw, errors="coerce").fillna(0.0).clip(lower=0.0)
    if raw.sum() <= 0:
        raw = pd.Series(1.0, index=raw.index)
    w = raw / raw.sum()
    if max_weight <= 0:
        raise ValueError("max_weight must be positive")
    if max_weight * len(w) + 1e-12 < 1.0:
        # Infeasible cap; fall back to equal weights across available names.
        return pd.Series(1.0 / len(w), index=w.index)

    capped = pd.Series(0.0, index=w.index)
    remaining = w.copy()
    remaining_mass = 1.0
    free = pd.Series(True, index=w.index)
    for _ in range(len(w) + 1):
        if not free.any():
            break
        alloc = remaining[free] / remaining[free].sum() * remaining_mass
        over = alloc > max_weight
        if not over.any():
            capped.loc[alloc.index] = alloc
            break
        capped.loc[alloc[over].index] = max_weight
        remaining_mass = 1.0 - capped.sum()
        free.loc[alloc[over].index] = False
        remaining.loc[~free] = 0.0
    if capped.sum() <= 0:
        capped = pd.Series(1.0 / len(w), index=w.index)
    else:
        capped = capped / capped.sum()
    return capped


def _cap_and_normalize(raw: pd.Series, max_weight: float) -> pd.Series:
    """Compatibility alias for tests and earlier v1.2 scaffolds."""
    return _project_long_only_with_cap(raw, max_weight)


def equal_weight(names: pd.Series, max_weight: float) -> pd.Series:
    raw = pd.Series(1.0, index=names.astype(str))
    return _project_long_only_with_cap(raw, max_weight)


def rank_long_only(frame: pd.DataFrame, signal: str, *, top_fraction: float, max_weight: float) -> pd.Series:
    if signal not in frame.columns:
        return pd.Series(dtype="float64")
    scores = pd.to_numeric(frame[signal], errors="coerce")
    valid = frame.loc[scores.notna(), ["security_id"]].copy()
    valid["score"] = scores[scores.notna()].to_numpy()
    if valid.empty:
        return pd.Series(dtype="float64")
    n_top = max(1, int(np.ceil(len(valid) * top_fraction)))
    selected = valid.sort_values("score", ascending=False).head(n_top)
    ranks = selected["score"].rank(method="first", ascending=True)
    raw = pd.Series(ranks.to_numpy(dtype="float64"), index=selected["security_id"].astype(str))
    return _project_long_only_with_cap(raw, max_weight)


def build_monthly_weights(signals: pd.DataFrame, cfg: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    pcfg = cfg.get("portfolio", {})
    max_weight = float(pcfg.get("max_weight", 0.02))
    top_fraction = float(pcfg.get("top_fraction", 0.30))
    min_names = int(cfg.get("universe", {}).get("min_names_per_rebalance", 50))
    specs: list[StrategySpec] = []
    for item in pcfg.get("strategies", []):
        method = item.get("method", item.get("weighting"))
        if method == "equal":
            method = "equal_weight"
        elif method == "rank":
            method = "rank_long_only"
        specs.append(StrategySpec(name=item["name"], method=method, signal=item.get("signal")))
    if not specs:
        raise ValueError("No strategies configured")

    weight_rows: list[dict[str, Any]] = []
    diag_rows: list[dict[str, Any]] = []
    prev: dict[str, pd.Series] = {}

    for signal_date, g in signals.groupby("signal_date", sort=True):
        n_names = int(g["security_id"].nunique())
        if n_names < min_names:
            continue
        for spec in specs:
            if spec.method == "equal_weight":
                weights = equal_weight(g["security_id"], max_weight)
            elif spec.method == "rank_long_only" and spec.signal:
                weights = rank_long_only(g, spec.signal, top_fraction=top_fraction, max_weight=max_weight)
            else:
                raise ValueError(f"Unsupported strategy spec: {spec}")
            if weights.empty:
                diag_rows.append(
                    {
                        "strategy": spec.name,
                        "rebalance_date": signal_date,
                        "n_names": n_names,
                        "n_weighted": 0,
                        "weight_sum": 0.0,
                        "weight_sum_abs_error": np.nan,
                        "max_weight": np.nan,
                        "one_way_turnover": np.nan,
                    }
                )
                continue
            prev_w = prev.get(spec.name, pd.Series(dtype="float64"))
            union = weights.index.union(prev_w.index)
            turnover = 0.5 * (weights.reindex(union, fill_value=0.0) - prev_w.reindex(union, fill_value=0.0)).abs().sum()
            prev[spec.name] = weights
            for security_id, weight in weights.items():
                weight_rows.append(
                    {
                        "run_id": f"v1.2_{spec.name}",
                        "strategy": spec.name,
                        "rebalance_date": signal_date,
                        "security_id": security_id,
                        "target_weight": float(weight),
                    }
                )
            diag_rows.append(
                {
                    "strategy": spec.name,
                    "rebalance_date": signal_date,
                    "n_names": n_names,
                    "n_weighted": int(weights.shape[0]),
                    "weight_sum": float(weights.sum()),
                    "weight_sum_abs_error": float(abs(weights.sum() - 1.0)),
                    "max_weight": float(weights.max()),
                    "one_way_turnover": float(turnover),
                }
            )

    weights_df = pd.DataFrame(weight_rows)
    diag_df = pd.DataFrame(diag_rows)
    return weights_df, diag_df


def build_daily_returns(weights: pd.DataFrame, prices: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    if weights.empty or prices.empty:
        return pd.DataFrame()
    prices = prices.copy()
    prices["trade_date"] = pd.to_datetime(prices["trade_date"])
    price_dates = pd.Series(sorted(prices["trade_date"].dropna().unique()))
    ecfg = cfg.get("execution", cfg.get("costs", {}))
    linear_bps = float(ecfg.get("linear_cost_bps", ecfg.get("linear_bps_per_one_way_turnover", 5.0)))
    spread_bps = float(ecfg.get("spread_cost_bps", ecfg.get("spread_bps_per_one_way_turnover", 7.5)))
    impact_bps = float(ecfg.get("impact_cost_bps_per_one_way_turnover", ecfg.get("impact_bps_per_one_way_turnover", 15.0)))
    capacity_bps = float(ecfg.get("capacity_adjusted_extra_bps_per_one_way_turnover", ecfg.get("capacity_bps_per_one_way_turnover", 25.0)))

    rows: list[dict[str, Any]] = []
    prev_weights: dict[str, pd.Series] = {}
    diag_turnover = (
        weights.groupby(["strategy", "rebalance_date"])["target_weight"].sum().reset_index().sort_values(["strategy", "rebalance_date"])
    )

    for (strategy, rebalance_date), wg in weights.groupby(["strategy", "rebalance_date"], sort=True):
        rebalance_date = pd.Timestamp(rebalance_date)
        later_rebalances = diag_turnover.loc[
            (diag_turnover["strategy"] == strategy) & (pd.to_datetime(diag_turnover["rebalance_date"]) > rebalance_date),
            "rebalance_date",
        ]
        next_rebalance = pd.Timestamp(later_rebalances.min()) if not later_rebalances.empty else None
        period_dates = price_dates[price_dates > rebalance_date]
        if next_rebalance is not None:
            period_dates = period_dates[period_dates <= next_rebalance]
        if period_dates.empty:
            continue
        w = wg.set_index("security_id")["target_weight"].astype(float)
        prev = prev_weights.get(strategy, pd.Series(dtype="float64"))
        union = w.index.union(prev.index)
        one_way_turnover = 0.5 * (w.reindex(union, fill_value=0.0) - prev.reindex(union, fill_value=0.0)).abs().sum()
        prev_weights[strategy] = w
        price_slice = prices.loc[prices["trade_date"].isin(period_dates) & prices["security_id"].isin(w.index)]
        merged = price_slice.merge(w.rename("weight"), left_on="security_id", right_index=True, how="inner")
        daily = merged.groupby("trade_date").apply(lambda x: float((x["ret_adj"].fillna(0.0) * x["weight"]).sum()), include_groups=False)
        for trade_date, gross in daily.items():
            is_first = pd.Timestamp(trade_date) == pd.Timestamp(period_dates.iloc[0])
            linear_cost = one_way_turnover * linear_bps / 10000.0 if is_first else 0.0
            spread_cost = one_way_turnover * spread_bps / 10000.0 if is_first else 0.0
            impact_cost = one_way_turnover * impact_bps / 10000.0 if is_first else 0.0
            capacity_cost = one_way_turnover * capacity_bps / 10000.0 if is_first else 0.0
            rows.extend(
                [
                    {"run_id": f"v1.2_{strategy}", "strategy": strategy, "cost_tier": "gross", "trade_date": trade_date, "daily_return": gross},
                    {"run_id": f"v1.2_{strategy}", "strategy": strategy, "cost_tier": "linear_net", "trade_date": trade_date, "daily_return": gross - linear_cost},
                    {"run_id": f"v1.2_{strategy}", "strategy": strategy, "cost_tier": "spread_net", "trade_date": trade_date, "daily_return": gross - linear_cost - spread_cost},
                    {"run_id": f"v1.2_{strategy}", "strategy": strategy, "cost_tier": "impact_net", "trade_date": trade_date, "daily_return": gross - linear_cost - spread_cost - impact_cost},
                    {"run_id": f"v1.2_{strategy}", "strategy": strategy, "cost_tier": "capacity_adjusted", "trade_date": trade_date, "daily_return": gross - linear_cost - spread_cost - impact_cost - capacity_cost},
                ]
            )
    out = pd.DataFrame(rows)
    if not out.empty:
        out["trade_date"] = pd.to_datetime(out["trade_date"])
        out = out.sort_values(["strategy", "cost_tier", "trade_date"]).reset_index(drop=True)
    return out


def max_drawdown(returns: pd.Series) -> float:
    wealth = (1.0 + returns.fillna(0.0)).cumprod()
    dd = wealth / wealth.cummax() - 1.0
    return float(dd.min()) if not dd.empty else np.nan


def historical_var_es(returns: pd.Series, level: float) -> tuple[float, float]:
    r = pd.to_numeric(returns, errors="coerce").dropna()
    if r.empty:
        return np.nan, np.nan
    var = -float(np.quantile(r, 1.0 - level))
    tail = r[r <= -var]
    es = -float(tail.mean()) if not tail.empty else var
    return var, es


def summarize_returns(daily_returns: pd.DataFrame, cfg: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    annualization = float(cfg.get("risk", {}).get("annualization", cfg.get("risk", {}).get("annualization_factor", 252)))
    levels = cfg.get("risk", {}).get("var_levels", [0.95, 0.99])
    metrics_rows: list[dict[str, Any]] = []
    wealth_rows: list[dict[str, Any]] = []
    for (strategy, cost_tier), g in daily_returns.groupby(["strategy", "cost_tier"], sort=True):
        r = pd.to_numeric(g["daily_return"], errors="coerce").fillna(0.0)
        n = int(r.shape[0])
        if n == 0:
            continue
        ending_wealth = float((1.0 + r).prod())
        ann_ret = ending_wealth ** (annualization / n) - 1.0 if ending_wealth > 0 else np.nan
        ann_vol = float(r.std(ddof=1) * np.sqrt(annualization)) if n > 1 else np.nan
        sharpe = float(ann_ret / ann_vol) if ann_vol and ann_vol > 0 else np.nan
        row = {
            "strategy": strategy,
            "cost_tier": cost_tier,
            "n_days": n,
            "annualized_return": ann_ret,
            "annualized_volatility": ann_vol,
            "sharpe": sharpe,
            "max_drawdown": max_drawdown(r),
            "ending_wealth": ending_wealth,
        }
        for level in levels:
            var, es = historical_var_es(r, float(level))
            suffix = int(float(level) * 100)
            row[f"var_{suffix}"] = var
            row[f"es_{suffix}"] = es
        metrics_rows.append(row)
        wealth = (1.0 + r).cumprod()
        for date, value in zip(g["trade_date"], wealth):
            wealth_rows.append({"strategy": strategy, "cost_tier": cost_tier, "trade_date": date, "wealth": float(value)})
    return pd.DataFrame(metrics_rows), pd.DataFrame(wealth_rows)


def build_public_comparison(metrics: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    paths = cfg.get("paths", {})
    public_files = [paths.get("public_cost_metrics_path"), paths.get("public_optimized_metrics_path")]
    public_frames = []
    for path in public_files:
        if path and Path(path).exists():
            df = pd.read_csv(path)
            df["source"] = Path(path).name
            public_frames.append(df)
    if public_frames:
        pub = pd.concat(public_frames, ignore_index=True)
        if "sharpe" in pub.columns:
            best = pub.sort_values("sharpe", ascending=False).head(1).iloc[0]
            rows.append(
                {
                    "route": "public_mvp_best_available",
                    "strategy": best.get("strategy", "unknown"),
                    "cost_tier": best.get("cost_tier", "unknown"),
                    "sharpe": best.get("sharpe", np.nan),
                    "annualized_return": best.get("annualized_return", np.nan),
                    "max_drawdown": best.get("max_drawdown", np.nan),
                    "source": best.get("source", "public_artifact"),
                }
            )
    if not metrics.empty:
        best_wrds = metrics.sort_values("sharpe", ascending=False).head(1).iloc[0]
        rows.append(
            {
                "route": "wrds_institutional_best_current",
                "strategy": best_wrds.get("strategy", "unknown"),
                "cost_tier": best_wrds.get("cost_tier", "unknown"),
                "sharpe": best_wrds.get("sharpe", np.nan),
                "annualized_return": best_wrds.get("annualized_return", np.nan),
                "max_drawdown": best_wrds.get("max_drawdown", np.nan),
                "source": "wrds_portfolio_risk",
            }
        )
    return pd.DataFrame(rows)


def acceptance_summary(signals: pd.DataFrame, prices: pd.DataFrame, weights: pd.DataFrame, diag: pd.DataFrame, metrics: pd.DataFrame, comparison: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    acfg = cfg.get("acceptance", {})
    max_error = float(diag["weight_sum_abs_error"].max()) if not diag.empty else np.inf
    rows = [
        {"gate": "wrds_signal_rows_positive", "passed": int(signals.shape[0]) >= int(acfg.get("min_wrds_signal_rows", 1)), "detail": f"rows={signals.shape[0]}"},
        {"gate": "wrds_price_rows_positive", "passed": int(prices.shape[0]) >= int(acfg.get("min_wrds_price_rows", 1)), "detail": f"rows={prices.shape[0]}"},
        {"gate": "weights_generated", "passed": not weights.empty, "detail": f"rows={weights.shape[0]}"},
        {"gate": "weights_sum_to_one", "passed": max_error <= float(acfg.get("max_weight_sum_abs_error", 1e-8)), "detail": f"max_abs_error={max_error:.3g}"},
        {"gate": "metrics_generated", "passed": int(metrics.shape[0]) >= int(acfg.get("min_metric_rows", 1)), "detail": f"rows={metrics.shape[0]}"},
        {"gate": "tail_risk_present", "passed": all(col in metrics.columns for col in ["var_95", "es_95", "var_99", "es_99"]), "detail": "VaR/ES columns present"},
        {"gate": "public_comparison_generated", "passed": (not comparison.empty) or (not bool(acfg.get("require_public_comparison", True))), "detail": f"rows={comparison.shape[0]}"},
        {"gate": "no_live_trading_claim", "passed": True, "detail": "report explicitly states diagnostic use only"},
    ]
    return pd.DataFrame(rows)


def write_report(output_dir: Path, acceptance: pd.DataFrame, metrics: pd.DataFrame, comparison: pd.DataFrame) -> Path:
    lines = [
        "# v1.2.0 WRDS Portfolio/Risk Extension Report",
        "",
        "This report extends the v1.1.0 WRDS signal panel into aggregate portfolio and risk diagnostics.",
        "It is not a market-beating claim and not a live-trading claim.",
        "Licensed WRDS rows are not printed or redistributed; only aggregate diagnostics are reported.",
        "",
        "## Acceptance summary",
        "",
        acceptance.to_csv(index=False),
        "",
        "## Best WRDS metric rows",
        "",
        metrics.sort_values("sharpe", ascending=False).head(20).to_csv(index=False) if not metrics.empty else "No metrics available.",
        "",
        "## Public-vs-WRDS portfolio comparison",
        "",
        comparison.to_csv(index=False) if not comparison.empty else "No comparison available.",
    ]
    text = "\n".join(lines)
    path = output_dir / "wrds_portfolio_risk_report.md"
    path.write_text(text, encoding="utf-8")
    # Backward-compatible filename expected by the first v1.2 unit test.
    legacy_path = output_dir / "wrds_portfolio_report.md"
    legacy_path.write_text(text, encoding="utf-8")
    return path


def run_wrds_portfolio_risk(config_path: str | Path) -> dict[str, Any]:
    cfg = load_config(config_path)
    output_dir = Path(cfg.get("paths", {}).get("output_dir", "data/processed/wrds_portfolio_risk"))
    output_dir.mkdir(parents=True, exist_ok=True)
    db_path = cfg.get("paths", {}).get("db_path", "data/processed/research.duckdb")

    signals, prices = read_wrds_inputs(db_path, cfg)
    weights, diag = build_monthly_weights(signals, cfg)
    daily = build_daily_returns(weights, prices, cfg)
    metrics, wealth = summarize_returns(daily, cfg)
    comparison = build_public_comparison(metrics, cfg)
    acceptance = acceptance_summary(signals, prices, weights, diag, metrics, comparison, cfg)

    daily.to_csv(output_dir / "wrds_portfolio_daily_returns.csv", index=False)
    wealth.to_csv(output_dir / "wrds_portfolio_cumulative_wealth.csv", index=False)
    metrics.to_csv(output_dir / "wrds_portfolio_metrics.csv", index=False)
    weights.to_csv(output_dir / "wrds_portfolio_weights.csv", index=False)
    diag.to_csv(output_dir / "wrds_portfolio_rebalance_diagnostics.csv", index=False)
    comparison.to_csv(output_dir / "public_vs_wrds_portfolio_comparison.csv", index=False)
    acceptance.to_csv(output_dir / "wrds_portfolio_acceptance_summary.csv", index=False)
    report_path = write_report(output_dir, acceptance, metrics, comparison)

    return {
        "output_dir": str(output_dir),
        "signal_rows": int(signals.shape[0]),
        "price_rows": int(prices.shape[0]),
        "weight_rows": int(weights.shape[0]),
        "daily_return_rows": int(daily.shape[0]),
        "metric_rows": int(metrics.shape[0]),
        "acceptance_passed": f"{int(acceptance['passed'].sum())}/{len(acceptance)}",
        "report": str(report_path),
    }
