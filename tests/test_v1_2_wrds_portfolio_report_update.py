from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from src.reporting.wrds_portfolio_report import run_wrds_portfolio_report_update


def test_v12_wrds_portfolio_report_update_generates_release_docs(tmp_path: Path) -> None:
    portfolio_dir = tmp_path / "wrds_portfolio_risk"
    comparison_dir = tmp_path / "wrds_comparison"
    signal_dir = tmp_path / "signals_wrds_full"
    docs_dir = tmp_path / "docs"
    for d in [portfolio_dir, comparison_dir, signal_dir, docs_dir]:
        d.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        {
            "gate": ["weights_sum_to_one", "tail_risk_present"],
            "passed": [True, True],
            "detail": ["ok", "ok"],
        }
    ).to_csv(portfolio_dir / "wrds_portfolio_acceptance_summary.csv", index=False)
    pd.DataFrame(
        {
            "strategy": ["wrds_equal_weight"],
            "cost_tier": ["gross"],
            "annualized_return": [0.10],
            "annualized_volatility": [0.15],
            "sharpe": [0.67],
            "max_drawdown": [-0.22],
            "var_95": [0.012],
            "es_95": [0.021],
        }
    ).to_csv(portfolio_dir / "wrds_portfolio_metrics.csv", index=False)
    pd.DataFrame(
        {
            "route": ["public_mvp", "wrds_institutional"],
            "strategy": ["rank_composite", "wrds_rank_composite"],
            "sharpe": [1.0, 0.8],
        }
    ).to_csv(portfolio_dir / "public_vs_wrds_portfolio_comparison.csv", index=False)
    pd.DataFrame(
        {
            "rebalance_date": ["2020-01-31"],
            "strategy": ["wrds_equal_weight"],
            "n_names": [100],
            "weight_sum": [1.0],
        }
    ).to_csv(portfolio_dir / "wrds_portfolio_rebalance_diagnostics.csv", index=False)
    (portfolio_dir / "wrds_portfolio_risk_report.md").write_text(
        "This is not a market-beating claim and not a live-trading claim. Raw WRDS rows are not included.",
        encoding="utf-8",
    )
    pd.DataFrame(
        {
            "signal_date": ["2020-01-31"],
            "n_names": [100],
            "pct_value": [0.9],
            "pct_quality": [0.9],
        }
    ).to_csv(signal_dir / "wrds_value_quality_coverage.csv", index=False)

    cfg = {
        "paths": {
            "wrds_portfolio_dir": str(portfolio_dir),
            "wrds_comparison_dir": str(comparison_dir),
            "wrds_signal_dir": str(signal_dir),
            "docs_dir": str(docs_dir),
        },
        "release": {"version": "v1.2.0"},
    }
    cfg_path = tmp_path / "wrds_portfolio_release.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    result = run_wrds_portfolio_report_update(cfg_path)

    assert Path(result["report_path"]).exists()
    assert Path(result["model_validation_addendum_path"]).exists()
    assert Path(result["release_notes_path"]).exists()
    assert Path(result["release_acceptance_path"]).exists()
    assert result["acceptance_passed"] == result["acceptance_rows"]

    report = Path(result["report_path"]).read_text(encoding="utf-8")
    notes = Path(result["release_notes_path"]).read_text(encoding="utf-8")
    assert "not a live-trading claim" in report.lower()
    assert "not a market-beating claim" in notes.lower()
    assert "licensed WRDS raw rows" in notes or "Licensed WRDS raw rows" in notes
