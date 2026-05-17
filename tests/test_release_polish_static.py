from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_streamlit_use_container_width_removed() -> None:
    dashboard = ROOT / "dashboard"
    offenders: list[str] = []
    for path in dashboard.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if "use_container_width" in text:
            offenders.append(str(path.relative_to(ROOT)))
    assert not offenders, f"Deprecated use_container_width remains in: {offenders}"


def test_github_ci_workflow_exists() -> None:
    path = ROOT / ".github" / "workflows" / "ci.yml"
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "pytest -q" in text
    assert "python-version" in text


def test_release_docs_exist() -> None:
    required = [
        "docs/github_release_notes_v1.md",
        "docs/recruiter_one_pager.md",
        "docs/interview_qa_bank.md",
        "docs/next_extensions_wrds.md",
        "scripts/final_release_check.sh",
    ]
    missing = [p for p in required if not (ROOT / p).exists()]
    assert not missing, f"Missing release polish files: {missing}"


def test_release_notes_keep_limitations_visible() -> None:
    text = (ROOT / "docs" / "github_release_notes_v1.md").read_text(encoding="utf-8")
    required_phrases = [
        "not a market-beating claim",
        "research_supported_with_limitations",
        "PBO-style proxy failed",
        "Public MVP route",
    ]
    for phrase in required_phrases:
        assert phrase in text
