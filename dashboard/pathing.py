"""Dashboard import-path helpers.

Streamlit can execute page scripts with a script-local sys.path. The app and
page files add the repository root before importing dashboard.common; this
module documents that behavior for maintainers and tests.
"""

from __future__ import annotations

from pathlib import Path
import sys


def ensure_project_root(current_file: str | Path) -> Path:
    """Add the repository root and dashboard directory to sys.path."""
    path = Path(current_file).resolve()
    for parent in path.parents:
        if (parent / "pyproject.toml").exists() and (parent / "dashboard").is_dir():
            root = parent
            break
    else:
        root = path.parents[1]
    dashboard_dir = root / "dashboard"
    for candidate in (root, dashboard_dir):
        candidate_str = str(candidate)
        if candidate_str not in sys.path:
            sys.path.insert(0, candidate_str)
    return root
