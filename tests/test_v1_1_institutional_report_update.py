from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from src.reporting.institutional_report import dataframe_to_markdown, run_institutional_report_update


def test_dataframe_to_markdown_does_not_require_tabulate() -> None:
    frame = pd.DataFrame({"a": [1], "b": ["x"]})
    text = dataframe_to_markdown(frame)
    assert "| a | b |" in text
    assert "| 1 | x |" in text


def test_institutional_report_update_writes_outputs(tmp_path: Path) -> None:
    signals = tmp_path / "signals"
    wrds = tmp_path / "signals_wrds_full"
    comparison = tmp_path / "comparison"
    docs = tmp_path / "docs"
    for d in [signals, wrds, comparison, docs]:
        d.mkdir(parents=True, exist_ok=True)

    pd.DataFrame({
        "route": ["public_mvp", "wrds_institutional"],
        "signal_rows": [10, 100],
        "n_signal_dates": [2, 2],
        "n_securities": [5, 50],
        "mean_value_coverage": [0.0, 0.8],
        "mean_quality_coverage": [0.0, 0.9],
        "has_signal_panel": [True, True],
    }).to_csv(comparison / "public_vs_wrds_panel_summary.csv", index=False)
    pd.DataFrame({
        "signal": ["composite_score"],
        "horizon_months": [1],
        "public_rank_ic_mean": [-0.01],
        "wrds_rank_ic_mean": [0.05],
        "delta_rank_ic_mean": [0.06],
    }).to_csv(comparison / "public_vs_wrds_ic_comparison.csv", index=False)
    pd.DataFrame({
        "gate": ["wrds_value_coverage_positive", "wrds_quality_coverage_positive"],
        "passed": [True, True],
        "detail": ["ok", "ok"],
    }).to_csv(comparison / "public_vs_wrds_acceptance_summary.csv", index=False)
    pd.DataFrame({
        "run_id": ["v1.1_wrds"],
        "source_table": ["fundamentals_pti"],
        "feature_name": ["fundamentals_pti"],
        "passed": [True],
        "n": [123],
    }).to_csv(comparison / "wrds_pit_audit_summary.csv", index=False)

    cfg = {
        "paths": {
            "public_signal_dir": str(signals),
            "wrds_signal_dir": str(wrds),
            "comparison_dir": str(comparison),
            "output_dir": str(docs),
            "database_path": str(tmp_path / "missing.duckdb"),
        },
        "reporting": {"include_duckdb_counts": False},
    }
    cfg_path = tmp_path / "wrds_report.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    outputs = run_institutional_report_update(cfg_path)
    assert outputs["institutional_report"].exists()
    assert outputs["model_validation_addendum"].exists()
    assert outputs["release_notes"].exists()
    assert outputs["release_acceptance"].exists()
    report = outputs["institutional_report"].read_text(encoding="utf-8")
    assert "not a live-trading claim" in report
    assert "WRDS" in report
