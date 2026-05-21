from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.reporting.wrds_project_audit import AuditConfig, run_audit


def test_project_audit_repo_only(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text("pandas>=2.2.0,<2.3\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(".env\n*.duckdb\ndata/raw/**\ndata/interim/**\ndata/processed/**\n", encoding="utf-8")
    portfolio = tmp_path / "data/processed/wrds_portfolio_risk"
    signal = tmp_path / "data/processed/signals_wrds_full"
    portfolio.mkdir(parents=True)
    signal.mkdir(parents=True)
    for name in [
        "wrds_portfolio_metrics.csv",
        "wrds_portfolio_daily_returns.csv",
        "wrds_portfolio_cumulative_wealth.csv",
        "wrds_portfolio_rebalance_diagnostics.csv",
        "public_vs_wrds_portfolio_comparison.csv",
    ]:
        pd.DataFrame([{"x": 1}]).to_csv(portfolio / name, index=False)
    pd.DataFrame([{"gate": "x", "passed": True, "detail": "ok"}]).to_csv(portfolio / "wrds_portfolio_acceptance_summary.csv", index=False)
    (portfolio / "wrds_portfolio_risk_report.md").write_text("not a live-trading claim", encoding="utf-8")
    for name in ["signal_ic_summary.csv", "wrds_value_quality_coverage.csv", "wrds_factor_signals_monthly.csv"]:
        pd.DataFrame([{"x": 1}]).to_csv(signal / name, index=False)

    frame, csv_path, md_path = run_audit(
        AuditConfig(
            project_root=tmp_path,
            portfolio_dir=Path("data/processed/wrds_portfolio_risk"),
            signal_dir=Path("data/processed/signals_wrds_full"),
            output_dir=Path("docs/audit"),
            scan_text_files=True,
        )
    )
    assert csv_path.exists()
    assert md_path.exists()
    assert "no_secrets_files_committed" in set(frame["check"])
    assert frame.loc[frame["check"] == "wrds_portfolio_acceptance_all_passed", "status"].iloc[0] == "PASS"
