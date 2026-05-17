from __future__ import annotations

import numpy as np
import pandas as pd

from src.portfolio.baseline import StrategySpec, build_weights_for_signal_date, rank_weight_long_only
from src.portfolio.weights import equal_weight, one_way_turnover, project_long_only_with_cap


def test_equal_weight_respects_cap_and_sums_to_one() -> None:
    ids = [f"US:{i:02d}" for i in range(40)]
    weights = equal_weight(ids, max_weight=0.03)
    assert abs(weights.sum() - 1.0) < 1e-10
    assert weights.max() <= 0.03 + 1e-10
    assert (weights >= 0).all()


def test_rank_weight_long_only_zeroes_low_scores_but_remains_feasible() -> None:
    scores = pd.Series(np.arange(50, dtype=float), index=[f"US:{i:02d}" for i in range(50)])
    weights = rank_weight_long_only(scores, max_weight=0.03, bottom_quantile_zero_weight=True)
    assert abs(weights.sum() - 1.0) < 1e-10
    assert weights.max() <= 0.03 + 1e-10
    assert (weights >= 0).all()
    assert weights.loc["US:49"] > weights.loc["US:10"]
    assert weights.loc["US:00"] == 0.0


def test_project_long_only_with_cap_raises_when_infeasible() -> None:
    raw = pd.Series([1.0, 2.0, 3.0], index=["a", "b", "c"])
    try:
        project_long_only_with_cap(raw, max_weight=0.20)
    except ValueError as exc:
        assert "infeasible" in str(exc) or "cannot satisfy" in str(exc)
    else:
        raise AssertionError("expected infeasible cap to raise ValueError")


def test_build_weights_for_signal_date_returns_diagnostics() -> None:
    frame = pd.DataFrame(
        {
            "security_id": [f"US:{i:02d}" for i in range(40)],
            "signal_date": pd.Timestamp("2020-01-31"),
            "composite_score": np.linspace(-1, 1, 40),
        }
    )
    spec = StrategySpec(
        name="rank_composite_long_only",
        strategy_type="rank_weight_long_only",
        signal="composite_score",
        max_weight=0.04,
    )
    weights, diagnostics = build_weights_for_signal_date(frame, spec)
    assert abs(weights.sum() - 1.0) < 1e-10
    assert diagnostics.fully_invested_error < 1e-10
    assert diagnostics.max_weight_breach == 0.0


def test_one_way_turnover_aligns_names() -> None:
    prev = pd.Series({"a": 0.5, "b": 0.5})
    target = pd.Series({"b": 0.25, "c": 0.75})
    assert one_way_turnover(prev, target) == 0.75
