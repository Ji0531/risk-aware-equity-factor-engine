from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_streamlit_use_container_width_removed_from_source() -> None:
    offenders: list[str] = []
    for path in (PROJECT_ROOT / "dashboard").rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        if "use_container_width" in text:
            offenders.append(str(path.relative_to(PROJECT_ROOT)))
    assert not offenders, f"Deprecated use_container_width remains in: {offenders}"


def test_final_release_check_ignores_bytecode_false_positives() -> None:
    script = (PROJECT_ROOT / "scripts" / "final_release_check.sh").read_text(encoding="utf-8")
    assert "__pycache__" in script
    assert "*.pyc" in script
    assert "--include='*.py'" in script
    assert "PYTHONDONTWRITEBYTECODE=1" in script


def test_release_docs_exist_and_keep_limitations() -> None:
    required = [
        "docs/github_release_notes_v1.md",
        "docs/recruiter_one_pager.md",
        "docs/interview_qa_bank.md",
        "docs/next_extensions_wrds.md",
    ]
    for rel in required:
        assert (PROJECT_ROOT / rel).exists(), rel

    release_notes = (PROJECT_ROOT / "docs" / "github_release_notes_v1.md").read_text(encoding="utf-8")
    assert "PBO" in release_notes or "pbo" in release_notes
    assert "limitations" in release_notes.lower()
    assert "not" in release_notes.lower() and "live" in release_notes.lower()


def test_report_builder_uses_stable_pdf_metadata() -> None:
    text = (PROJECT_ROOT / "src" / "reporting" / "report_builder.py").read_text(encoding="utf-8")
    assert "stable_metadata" in text
    assert "CreationDate" in text
    assert "ModDate" in text
