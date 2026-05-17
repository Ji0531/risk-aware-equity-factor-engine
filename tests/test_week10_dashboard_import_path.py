from __future__ import annotations

from pathlib import Path


def test_dashboard_entrypoints_bootstrap_project_root_before_package_import() -> None:
    root = Path(__file__).resolve().parents[1]
    files = [root / "dashboard/app.py", *sorted((root / "dashboard/pages").glob("*.py"))]
    assert files
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "sys.path.insert" in text, f"{path} does not bootstrap sys.path"
        assert "_PROJECT_ROOT" in text, f"{path} does not compute project root"
        dashboard_import_idx = text.find("from dashboard.common")
        assert dashboard_import_idx > -1, f"{path} does not import dashboard.common"
        assert text.find("sys.path.insert") < dashboard_import_idx, (
            f"{path} imports dashboard.common before adding project root to sys.path"
        )


def test_dashboard_pathing_helper_exists() -> None:
    root = Path(__file__).resolve().parents[1]
    helper = root / "dashboard/pathing.py"
    text = helper.read_text(encoding="utf-8")
    assert "ensure_project_root" in text
    assert "pyproject.toml" in text
