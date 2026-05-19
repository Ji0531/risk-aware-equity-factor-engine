from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from src.reporting.wrds_validation_dashboard import run_wrds_validation_dashboard_update


def _write_csv(path: Path, frame: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)


def test_v1_3_wrds_validation_dashboard_update_writes_outputs(tmp_path: Path) -> None:
    signal_dir = tmp_path / "signals_wrds_full"
    comparison_dir = tmp_path / "wrds_comparison"
    portfolio_dir = tmp_path / "wrds_portfolio_risk"
    docs_dir = tmp_path / "docs"
    output_dir = tmp_path / "wrds_validation_dashboard"
    dashboard_page = tmp_path / "dashboard" / "pages" / "08_WRDS_Institutional.py"
    dashboard_page.parent.mkdir(parents=True, exist_ok=True)
    dashboard_page.write_text("# dashboard page", encoding="utf-8")

    _write_csv(signal_dir / "signal_ic_summary.csv", pd.DataFrame({"signal": ["composite_score"], "rank_ic_mean": [0.04]}))
    _write_csv(signal_dir / "wrds_value_quality_coverage.csv", pd.DataFrame({"signal_date": ["2020-01-31"], "pct_value": [0.8], "pct_quality": [0.9]}))
    _write_csv(
        comparison_dir / "public_vs_wrds_panel_summary.csv",
        pd.DataFrame(
            {
                "route": ["public_mvp", "wrds_institutional"],
                "signal_rows": [9631, 688455],
                "n_securities": [50, 7786],
                "mean_value_coverage": [0.0, 0.887],
                "mean_quality_coverage": [0.0, 0.937],
            }
        ),
    )
    _write_csv(comparison_dir / "public_vs_wrds_ic_comparison.csv", pd.DataFrame({"signal": ["composite_score"], "delta_rank_ic_mean": [0.1]}))
    _write_csv(
        portfolio_dir / "wrds_portfolio_metrics.csv",
        pd.DataFrame(
            {
                "strategy": ["wrds_rank_value_long_only"],
                "cost_tier": ["gross"],
                "sharpe": [0.9],
                "var_95": [0.01],
                "es_95": [0.02],
            }
        ),
    )
    _write_csv(portfolio_dir / "wrds_portfolio_acceptance_summary.csv", pd.DataFrame({"gate": ["weights_generated"], "passed": [True]}))
    _write_csv(portfolio_dir / "public_vs_wrds_portfolio_comparison.csv", pd.DataFrame({"route": ["wrds_institutional"], "metric": ["sharpe"]}))
    _write_csv(docs_dir / "v1_2_release_acceptance_summary.csv", pd.DataFrame({"gate": ["no_wrds_raw_rows_in_release"], "passed": [True]}))

    config = {
        "paths": {
            "wrds_signal_dir": str(signal_dir),
            "wrds_comparison_dir": str(comparison_dir),
            "wrds_portfolio_risk_dir": str(portfolio_dir),
            "docs_dir": str(docs_dir),
            "output_dir": str(output_dir),
            "dashboard_page": str(dashboard_page),
        },
        "inputs": {
            "wrds_signal_ic": "signal_ic_summary.csv",
            "wrds_signal_coverage": "wrds_value_quality_coverage.csv",
            "public_vs_wrds_signal_panel": "public_vs_wrds_panel_summary.csv",
            "public_vs_wrds_signal_ic": "public_vs_wrds_ic_comparison.csv",
            "wrds_portfolio_metrics": "wrds_portfolio_metrics.csv",
            "wrds_portfolio_acceptance": "wrds_portfolio_acceptance_summary.csv",
            "public_vs_wrds_portfolio": "public_vs_wrds_portfolio_comparison.csv",
            "v1_2_release_acceptance": "v1_2_release_acceptance_summary.csv",
        },
        "outputs": {
            "validation_dashboard_summary": "wrds_validation_dashboard_summary.csv",
            "dashboard_cards": "wrds_dashboard_cards.csv",
            "report": "v1_3_wrds_validation_dashboard_report.md",
            "release_notes": "release_notes_v1_3_0.md",
            "release_acceptance": "v1_3_release_acceptance_summary.csv",
            "release_checklist": "v1_3_release_checklist.md",
        },
        "acceptance": {
            "min_signal_rows": 1000,
            "min_wrds_securities": 100,
            "min_value_coverage": 0.1,
            "min_quality_coverage": 0.1,
        },
    }
    config_path = tmp_path / "wrds_validation_dashboard.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    result = run_wrds_validation_dashboard_update(config_path)

    assert result["acceptance_all_passed"] is True
    assert (output_dir / "wrds_validation_dashboard_summary.csv").exists()
    assert (output_dir / "wrds_dashboard_cards.csv").exists()
    assert (docs_dir / "v1_3_wrds_validation_dashboard_report.md").exists()
    assert (docs_dir / "release_notes_v1_3_0.md").exists()
    acceptance = pd.read_csv(docs_dir / "v1_3_release_acceptance_summary.csv")
    assert acceptance["passed"].all()
    notes = (docs_dir / "release_notes_v1_3_0.md").read_text(encoding="utf-8").lower()
    assert "not a live-trading claim" in notes
    assert "raw wrds rows are not included" in notes


def test_dashboard_page_uses_width_not_deprecated_container_width() -> None:
    page = Path("dashboard/pages/08_WRDS_Institutional.py")
    assert page.exists()
    text = page.read_text(encoding="utf-8")
    assert "use_container_width" not in text
    assert "width=\"stretch\"" in text
