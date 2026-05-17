from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.backtest.validation import ValidationConfig, build_acceptance_summary, load_validation_config


def test_validation_config_field_name_matches_acceptance_summary(tmp_path: Path):
    """Regression test for Week 9 config/acceptance field-name mismatch."""
    cost_sensitivity = pd.DataFrame(
        {
            "strategy": ["demo", "demo"],
            "cost_tier": ["gross", "capacity_adjusted"],
            "sharpe_decay_from_gross": [0.0, 0.10],
        }
    )
    acceptance = build_acceptance_summary(
        subperiods=pd.DataFrame(),
        cost_sensitivity=cost_sensitivity,
        purged_cv=pd.DataFrame(),
        bootstrap=pd.DataFrame(),
        pbo_proxy=pd.DataFrame(),
        risk_dir=tmp_path,
        regime_dir=tmp_path,
        optimized_dir=tmp_path,
        config=ValidationConfig(max_allowed_average_sharpe_decay_from_costs=0.25),
    )
    row = acceptance[acceptance["dimension"] == "transaction_cost_sensitivity"].iloc[0]
    assert bool(row["passed"])
    assert row["metric"] == "average_sharpe_decay_from_gross"


def test_load_validation_config_acceptance_gate_key(tmp_path: Path):
    cfg_path = tmp_path / "validation.yaml"
    cfg_path.write_text(
        """
acceptance_gate:
  maximum_allowed_average_sharpe_decay_from_costs: 0.17
""".strip(),
        encoding="utf-8",
    )
    cfg, _ = load_validation_config(cfg_path)
    assert cfg.max_allowed_average_sharpe_decay_from_costs == 0.17
