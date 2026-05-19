from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_readme_preserves_recruiter_positioning() -> None:
    text = _read("README.md")
    assert "I did not just backtest factors" in text
    assert "not a market-beating claim" in text
    assert "not a live-trading" in text
    assert "Raw WRDS rows" in text or "Licensed WRDS" in text


def test_resume_and_interview_artifacts_exist_and_are_role_specific() -> None:
    resume = _read("docs/resume_final_bullets.md")
    interview = _read("docs/interview_final_script.md")
    assert "Quant Research" in resume
    assert "Portfolio / Risk Analyst" in resume
    assert "Quant Developer" in resume
    assert "30-second" in interview
    assert "60-second" in interview
    assert "5-minute" in interview
    assert "Why not claim alpha" in interview


def test_evidence_index_and_release_notes_keep_limitations() -> None:
    evidence = _read("docs/project_evidence_index.md")
    notes = _read("docs/release_notes_v1_4_1.md")
    for text in [evidence, notes]:
        assert "data/processed" in text or "Raw WRDS rows" in text
        assert "WRDS" in text
    assert "not a market-beating claim" in notes
    assert "not a live-trading claim" in notes
    assert "PBO" in notes or "overfitting" in notes
