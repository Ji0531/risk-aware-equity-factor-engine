from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from src.reporting.wrds_public_comparison import dataframe_to_markdown, run_public_vs_wrds_comparison


def _write_signal_dir(path: Path, *, wrds: bool) -> None:
    path.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "security_id": ["US:A", "US:B"] if not wrds else ["CRSP:1", "CRSP:2"],
            "signal_date": ["2020-01-31", "2020-01-31"],
            "value_z": [None, None] if not wrds else [0.1, -0.1],
            "quality_z": [None, None] if not wrds else [0.2, -0.2],
            "composite_score": [0.3, -0.3],
        }
    ).to_csv(path / ("wrds_factor_signals_monthly.csv" if wrds else "factor_signals_monthly.csv"), index=False)
    pd.DataFrame(
        {
            "signal": ["composite_score", "value_z"],
            "horizon_months": [1, 1],
            "pearson_mean": [0.01, 0.02],
            "pearson_t_stat": [1.0, 2.0],
            "rank_ic_mean": [0.02, 0.03],
            "rank_ic_t_stat": [2.0, 3.0],
            "rank_ic_hit_rate": [0.6, 0.7],
            "n_dates": [10, 10],
            "avg_names": [2, 2],
        }
    ).to_csv(path / "signal_ic_summary.csv", index=False)
    if wrds:
        pd.DataFrame(
            {
                "signal_date": ["2020-01-31"],
                "n_names": [2],
                "n_value": [2],
                "n_quality": [2],
                "pct_value": [1.0],
                "pct_quality": [1.0],
                "n_composite": [2],
            }
        ).to_csv(path / "wrds_value_quality_coverage.csv", index=False)


def test_public_vs_wrds_comparison_writes_outputs(tmp_path: Path) -> None:
    public_dir = tmp_path / "signals"
    wrds_dir = tmp_path / "signals_wrds_full"
    out_dir = tmp_path / "comparison"
    _write_signal_dir(public_dir, wrds=False)
    _write_signal_dir(wrds_dir, wrds=True)

    config = {
        "paths": {
            "db_path": str(tmp_path / "missing.duckdb"),
            "public_signal_dir": str(public_dir),
            "wrds_signal_dir_candidates": [str(wrds_dir)],
            "output_dir": str(out_dir),
        },
        "acceptance": {
            "min_wrds_value_coverage": 0.05,
            "min_wrds_quality_coverage": 0.05,
            "require_public_ic": True,
            "require_wrds_ic": True,
            "require_wrds_pit_no_failures": False,
        },
    }
    config_path = tmp_path / "wrds_comparison.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    result = run_public_vs_wrds_comparison(config_path)

    assert result.acceptance_rows >= 4
    assert (out_dir / "public_vs_wrds_panel_summary.csv").exists()
    assert (out_dir / "public_vs_wrds_ic_comparison.csv").exists()
    assert (out_dir / "public_vs_wrds_acceptance_summary.csv").exists()
    assert (out_dir / "public_vs_wrds_comparison_report.md").exists()
    acceptance = pd.read_csv(out_dir / "public_vs_wrds_acceptance_summary.csv")
    assert acceptance.loc[acceptance["gate"] == "wrds_value_coverage", "passed"].iloc[0] in [True, "True"]
    report = (out_dir / "public_vs_wrds_comparison_report.md").read_text(encoding="utf-8")
    assert "| route |" in report
    assert "live-trading" in report


def test_dataframe_to_markdown_does_not_require_tabulate() -> None:
    frame = pd.DataFrame({"a": [1.23456789, None], "b": ["x|y", "z"]})
    rendered = dataframe_to_markdown(frame)

    assert "| a | b |" in rendered
    assert "1.234568" in rendered
    assert "x\\|y" in rendered
