from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.reporting.wrds_visual_report import VisualReportConfig, run_visual_report
from src.reporting.experiment_registry import ExperimentRegistryConfig, run_experiment_registry


def _write_visual_inputs(base: Path) -> tuple[Path, Path]:
    portfolio = base / "portfolio"
    signals = base / "signals"
    portfolio.mkdir(parents=True)
    signals.mkdir(parents=True)

    pd.DataFrame(
        [
            {"strategy": "wrds_equal_weight", "cost_tier": "gross", "n_days": 3, "annualized_return": 0.10, "annualized_volatility": 0.20, "sharpe": 0.50, "max_drawdown": -0.02, "ending_wealth": 1.03, "var_95": 0.01, "es_95": 0.02, "var_99": 0.03, "es_99": 0.04},
            {"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "n_days": 3, "annualized_return": 0.12, "annualized_volatility": 0.10, "sharpe": 1.20, "max_drawdown": -0.01, "ending_wealth": 1.04, "var_95": 0.008, "es_95": 0.015, "var_99": 0.025, "es_99": 0.035},
            {"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "capacity_adjusted", "n_days": 3, "annualized_return": 0.11, "annualized_volatility": 0.10, "sharpe": 1.10, "max_drawdown": -0.01, "ending_wealth": 1.035, "var_95": 0.008, "es_95": 0.015, "var_99": 0.025, "es_99": 0.035},
        ]
    ).to_csv(portfolio / "wrds_portfolio_metrics.csv", index=False)
    pd.DataFrame(
        [
            {"strategy": "wrds_equal_weight", "cost_tier": "gross", "trade_date": "2020-01-01", "wealth": 1.0},
            {"strategy": "wrds_equal_weight", "cost_tier": "gross", "trade_date": "2020-01-02", "wealth": 1.02},
            {"strategy": "wrds_equal_weight", "cost_tier": "gross", "trade_date": "2020-01-03", "wealth": 1.01},
            {"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "trade_date": "2020-01-01", "wealth": 1.0},
            {"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "trade_date": "2020-01-02", "wealth": 1.01},
            {"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "trade_date": "2020-01-03", "wealth": 1.04},
        ]
    ).to_csv(portfolio / "wrds_portfolio_cumulative_wealth.csv", index=False)
    pd.DataFrame(
        [{"strategy": "wrds_equal_weight", "cost_tier": "gross", "trade_date": "2020-01-01", "daily_return": 0.0}]
    ).to_csv(portfolio / "wrds_portfolio_daily_returns.csv", index=False)
    pd.DataFrame(
        [
            {"strategy": "wrds_equal_weight", "rebalance_date": "2019-12-31", "one_way_turnover": 0.01},
            {"strategy": "wrds_rank_lowvol_long_only", "rebalance_date": "2019-12-31", "one_way_turnover": 0.10},
        ]
    ).to_csv(portfolio / "wrds_portfolio_rebalance_diagnostics.csv", index=False)
    pd.DataFrame([{"gate": "metrics_generated", "passed": True, "detail": "rows=3"}]).to_csv(portfolio / "wrds_portfolio_acceptance_summary.csv", index=False)
    pd.DataFrame(
        [
            {"route": "public_mvp_best_available", "strategy": "equal_weight", "cost_tier": "gross", "sharpe": 1.0, "annualized_return": 0.2, "max_drawdown": -0.3},
            {"route": "wrds_institutional_best_current", "strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "sharpe": 1.2, "annualized_return": 0.12, "max_drawdown": -0.1},
        ]
    ).to_csv(portfolio / "public_vs_wrds_portfolio_comparison.csv", index=False)
    pd.DataFrame(
        [
            {"signal": "lowvol_z", "horizon_months": 1, "rank_ic_mean": 0.1},
            {"signal": "quality_z", "horizon_months": 1, "rank_ic_mean": -0.02},
        ]
    ).to_csv(signals / "signal_ic_summary.csv", index=False)
    pd.DataFrame([{"signal": "quality_z", "coverage": 0.9}]).to_csv(signals / "wrds_value_quality_coverage.csv", index=False)
    pd.DataFrame([{"signal": "lowvol_z", "turnover": 0.1}]).to_csv(signals / "signal_turnover.csv", index=False)
    return portfolio, signals


def test_wrds_visual_report_smoke(tmp_path: Path) -> None:
    portfolio, signals = _write_visual_inputs(tmp_path)
    cfg_path = tmp_path / "visual.yaml"
    cfg_path.write_text(
        f"""
paths:
  portfolio_dir: {portfolio}
  signal_dir: {signals}
  output_dir: {tmp_path / 'plots'}
  report_path: {tmp_path / 'wrds_visual_report.md'}
plot:
  cost_tier: gross
  max_strategies: 12
  dpi: 72
""",
        encoding="utf-8",
    )
    result = run_visual_report(cfg_path)
    assert result["plots_created"] >= 8
    assert Path(result["report_path"]).exists()
    assert "not a live-trading claim" in Path(result["report_path"]).read_text(encoding="utf-8")


def test_experiment_registry_smoke(tmp_path: Path) -> None:
    exp_root = tmp_path / "experiments"
    exp = exp_root / "base"
    exp.mkdir(parents=True)
    pd.DataFrame(
        [{"strategy": "wrds_rank_lowvol_long_only", "cost_tier": "gross", "annualized_return": 0.1, "annualized_volatility": 0.1, "sharpe": 1.0, "max_drawdown": -0.1, "ending_wealth": 2.0}]
    ).to_csv(exp / "wrds_portfolio_metrics.csv", index=False)
    pd.DataFrame([{"gate": "x", "passed": True, "detail": "ok"}]).to_csv(exp / "wrds_portfolio_acceptance_summary.csv", index=False)
    (exp / "run_manifest.json").write_text('{"run_id":"base","notes":"smoke"}', encoding="utf-8")
    cfg_path = tmp_path / "registry.yaml"
    cfg_path.write_text(
        f"""
paths:
  experiments_root: {exp_root}
  output_csv: {tmp_path / 'experiment_registry.csv'}
  output_report: {tmp_path / 'experiment_registry_report.md'}
settings:
  default_cost_tier: gross
""",
        encoding="utf-8",
    )
    result = run_experiment_registry(cfg_path)
    assert result["rows"] == 1
    assert result["experiments"] == 1
    assert Path(result["output_report"]).exists()
