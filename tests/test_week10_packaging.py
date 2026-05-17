from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.reporting.artifact_loader import artifact_catalog, summarize_validation
from src.reporting.report_builder import build_packaging_bundle, build_final_report_markdown


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)


def test_week10_packaging_generates_core_documents(tmp_path: Path) -> None:
    (tmp_path / "configs").mkdir()
    (tmp_path / "src").mkdir()

    _write_csv(
        tmp_path / "data/processed/validation/validation_acceptance_summary.csv",
        [
            {
                "dimension": "subperiod_stability",
                "passed": True,
                "metric": "positive_sharpe_fraction",
                "value": 1.0,
                "overall_validation_gate_passed": True,
                "recommended_conclusion": "research_supported_with_limitations",
            },
            {
                "dimension": "pbo_proxy",
                "passed": False,
                "metric": "pbo_proxy_fraction_below_median_oos",
                "value": 0.58,
                "overall_validation_gate_passed": True,
                "recommended_conclusion": "research_supported_with_limitations",
            },
        ],
    )
    _write_csv(
        tmp_path / "data/processed/validation/validation_pbo_proxy.csv",
        [
            {
                "metric": "sharpe",
                "n_splits": 70,
                "n_candidates": 52,
                "pbo_proxy": 0.585714,
                "median_oos_rank_pct": 0.375,
                "mean_in_sample_metric": 1.30,
                "mean_oos_metric": 1.18,
            }
        ],
    )
    _write_csv(
        tmp_path / "data/processed/risk/risk_performance_summary.csv",
        [
            {
                "strategy": "equal_weight",
                "cost_tier": "gross",
                "annualized_return": 0.20,
                "annualized_volatility": 0.17,
                "sharpe": 1.13,
                "max_drawdown": -0.31,
                "var_95": 0.016,
                "es_95": 0.026,
            }
        ],
    )

    result = build_packaging_bundle(tmp_path, "docs", include_pdf=False)
    names = {p.name for p in result.files_written}
    assert "final_report.md" in names
    assert "final_report.html" in names
    assert "model_validation_memo.md" in names
    assert "recruiter_readme.md" in names
    assert "packaging_acceptance_summary.csv" in names
    report_text = (tmp_path / "docs/final_report.md").read_text(encoding="utf-8")
    assert "research_supported_with_limitations" in report_text
    assert "PBO" in report_text
    assert "live-trading" in report_text


def test_week10_validation_summary_preserves_pbo_warning(tmp_path: Path) -> None:
    (tmp_path / "configs").mkdir()
    (tmp_path / "src").mkdir()
    _write_csv(
        tmp_path / "data/processed/validation/validation_acceptance_summary.csv",
        [
            {
                "dimension": "pbo_proxy",
                "passed": False,
                "metric": "pbo_proxy_fraction_below_median_oos",
                "value": 0.585714,
                "overall_validation_gate_passed": True,
                "recommended_conclusion": "research_supported_with_limitations",
            }
        ],
    )
    _write_csv(
        tmp_path / "data/processed/validation/validation_pbo_proxy.csv",
        [{"metric": "sharpe", "pbo_proxy": 0.585714}],
    )
    summary = summarize_validation(tmp_path)
    assert summary["overall_passed"] is True
    assert summary["pbo_proxy"] == 0.585714
    assert summary["pbo_passed"] is False


def test_week10_final_report_handles_missing_artifacts(tmp_path: Path) -> None:
    (tmp_path / "configs").mkdir()
    (tmp_path / "src").mkdir()
    text = build_final_report_markdown(tmp_path)
    assert "No validation artifact" in text
    assert "Known limitations" in text
    catalog = artifact_catalog(tmp_path)
    assert "validation_acceptance" in set(catalog["artifact"])
