from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from src.reporting.final_recruiter_packaging import run_final_recruiter_packaging


def test_final_recruiter_packaging_generates_docs(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    dashboard_page = tmp_path / "dashboard" / "pages" / "09_Final_Recruiter_Package.py"
    dashboard_page.parent.mkdir(parents=True)

    for rel in [
        "final_report.md",
        "model_validation_memo.md",
        "v1_1_institutional_report.md",
        "v1_2_wrds_portfolio_risk_report.md",
        "v1_3_wrds_validation_dashboard_report.md",
        "release_notes_v1_3_0.md",
    ]:
        (docs / rel).write_text(
            "This is not a market-beating claim and not a live-trading claim. "
            "Raw WRDS rows are not included in the repository or release assets. "
            "PBO overfitting warning retained. Recommended conclusion: `ok`.",
            encoding="utf-8",
        )

    pd.DataFrame(
        {
            "gate": ["wrds_signal_panel_large_enough"],
            "passed": [True],
            "detail": ["signal_rows=688455"],
        }
    ).to_csv(docs / "v1_3_release_acceptance_summary.csv", index=False)

    cfg = {
        "project_root": str(tmp_path),
        "paths": {
            "docs_dir": str(docs),
            "dashboard_page": str(dashboard_page),
            "v1_final_report": str(docs / "final_report.md"),
            "v1_model_validation_memo": str(docs / "model_validation_memo.md"),
            "v1_1_report": str(docs / "v1_1_institutional_report.md"),
            "v1_2_report": str(docs / "v1_2_wrds_portfolio_risk_report.md"),
            "v1_3_report": str(docs / "v1_3_wrds_validation_dashboard_report.md"),
            "v1_3_acceptance": str(docs / "v1_3_release_acceptance_summary.csv"),
            "v1_3_release_notes": str(docs / "release_notes_v1_3_0.md"),
        },
        "outputs": {
            "final_recruiter_package": str(docs / "final_recruiter_package.md"),
            "resume_final_bullets": str(docs / "resume_final_bullets.md"),
            "interview_final_script": str(docs / "interview_final_script.md"),
            "project_evidence_index": str(docs / "project_evidence_index.md"),
            "release_notes": str(docs / "release_notes_v1_4_0.md"),
            "release_acceptance": str(docs / "v1_4_release_acceptance_summary.csv"),
            "release_checklist": str(docs / "v1_4_release_checklist.md"),
        },
    }
    config_path = tmp_path / "configs" / "final_recruiter_packaging.yaml"
    config_path.parent.mkdir()
    config_path.write_text(yaml.safe_dump(cfg), encoding="utf-8")

    result = run_final_recruiter_packaging(config_path)

    assert result["acceptance_passed"].endswith("/7")
    acceptance = pd.read_csv(docs / "v1_4_release_acceptance_summary.csv")
    assert acceptance["passed"].all()
    assert "not a live-trading claim" in (docs / "release_notes_v1_4_0.md").read_text(encoding="utf-8")
    assert dashboard_page.exists()
