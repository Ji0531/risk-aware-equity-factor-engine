from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = PROJECT_ROOT / "dashboard" / "pages" / "09_Final_Recruiter_Package.py"
GENERATOR_PATH = PROJECT_ROOT / "src" / "reporting" / "final_recruiter_packaging.py"


def test_final_recruiter_dashboard_page_imports_dashboard_common() -> None:
    text = PAGE_PATH.read_text(encoding="utf-8")

    assert "sys.path.insert" in text
    assert "_PROJECT_ROOT" in text
    assert "from dashboard.common import" in text
    assert "read_csv" in text
    assert "render_page_header" in text


def test_final_recruiter_dashboard_page_uses_streamlit_width_stretch() -> None:
    text = PAGE_PATH.read_text(encoding="utf-8")

    assert 'width="stretch"' in text
    assert "use_container_width" not in text


def test_final_recruiter_generator_emits_compliant_dashboard_page() -> None:
    text = GENERATOR_PATH.read_text(encoding="utf-8")

    assert "from dashboard.common import" in text
    assert 'width="stretch"' in text
    assert "use_container_width" not in text
    assert "Raw WRDS rows are not shown" in text or "Licensed WRDS raw rows" in text
