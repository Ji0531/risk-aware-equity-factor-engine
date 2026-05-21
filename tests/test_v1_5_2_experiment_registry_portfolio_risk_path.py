from pathlib import Path

import pandas as pd

from src.reporting.experiment_registry import ExperimentRegistryConfig, collect_registry, run_experiment_registry


def test_experiment_registry_finds_portfolio_risk_output_dir(tmp_path: Path):
    exp = tmp_path / "experiments" / "no_quality" / "portfolio_risk"
    exp.mkdir(parents=True)
    pd.DataFrame(
        {
            "strategy": ["wrds_rank_composite_long_only"],
            "cost_tier": ["gross"],
            "annualized_return": [0.12],
            "annualized_volatility": [0.18],
            "sharpe": [0.67],
            "max_drawdown": [-0.32],
            "ending_wealth": [4.2],
        }
    ).to_csv(exp / "wrds_portfolio_metrics.csv", index=False)
    pd.DataFrame(
        {
            "gate": ["weights_generated", "metrics_generated"],
            "passed": [True, True],
            "detail": ["rows=10", "rows=1"],
        }
    ).to_csv(exp / "wrds_portfolio_acceptance_summary.csv", index=False)

    cfg = ExperimentRegistryConfig(
        experiments_root=tmp_path / "experiments",
        output_csv=tmp_path / "experiments" / "experiment_registry.csv",
        output_report=tmp_path / "experiments" / "experiment_registry_report.md",
    )
    registry = collect_registry(cfg)

    assert len(registry) == 1
    assert registry.loc[0, "experiment"] == "no_quality"
    assert registry.loc[0, "acceptance_passed"] == "2/2"
    assert "portfolio_risk" in registry.loc[0, "metrics_path"]


def test_run_experiment_registry_writes_nonempty_registry_for_portfolio_risk(tmp_path: Path):
    exp = tmp_path / "experiments" / "lowvol_value" / "portfolio_risk"
    exp.mkdir(parents=True)
    pd.DataFrame(
        {
            "strategy": ["wrds_rank_lowvol_long_only"],
            "cost_tier": ["gross"],
            "annualized_return": [0.14],
            "annualized_volatility": [0.13],
            "sharpe": [1.03],
            "max_drawdown": [-0.35],
            "ending_wealth": [6.5],
        }
    ).to_csv(exp / "wrds_portfolio_metrics.csv", index=False)

    config = tmp_path / "registry.yaml"
    config.write_text(
        "paths:\n"
        f"  experiments_root: {tmp_path / 'experiments'}\n"
        f"  output_csv: {tmp_path / 'experiments' / 'experiment_registry.csv'}\n"
        f"  output_report: {tmp_path / 'experiments' / 'experiment_registry_report.md'}\n"
        "settings:\n"
        "  default_cost_tier: gross\n",
        encoding="utf-8",
    )

    summary = run_experiment_registry(config)
    assert summary["rows"] == 1
    assert summary["experiments"] == 1
    out = pd.read_csv(tmp_path / "experiments" / "experiment_registry.csv")
    assert out.loc[0, "experiment"] == "lowvol_value"
