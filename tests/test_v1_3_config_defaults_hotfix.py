from __future__ import annotations

from pathlib import Path

import yaml

from src.reporting.wrds_validation_dashboard import load_config


def test_v1_3_load_config_uses_default_docs_and_dashboard_paths(tmp_path: Path) -> None:
    config_path = tmp_path / "configs" / "wrds_validation_dashboard.yaml"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        yaml.safe_dump(
            {
                "paths": {
                    "wrds_signal_dir": "data/processed/signals_wrds_full",
                    "wrds_comparison_dir": "data/processed/wrds_comparison",
                    "wrds_portfolio_risk_dir": "data/processed/wrds_portfolio_risk",
                    "output_dir": "data/processed/wrds_validation_dashboard",
                }
            }
        ),
        encoding="utf-8",
    )

    cfg = load_config(config_path)

    assert cfg.paths.docs_dir.name == "docs"
    assert cfg.paths.dashboard_page.as_posix().endswith("dashboard/pages/08_WRDS_Institutional.py")
