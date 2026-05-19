from __future__ import annotations

import math

import pandas as pd

from src.signals.composite import weighted_composite, equal_weight_composite


def test_weighted_composite_handles_pd_na_object_columns() -> None:
    frame = pd.DataFrame(
        {
            "momentum_z": [1.0, pd.NA, 2.0],
            "lowvol_z": [0.0, 1.0, pd.NA],
            "liquidity_z": [pd.NA, 0.0, 2.0],
            "value_z": [pd.NA, pd.NA, pd.NA],
            "quality_z": [pd.NA, pd.NA, pd.NA],
        }
    )
    weights = {
        "momentum_z": 0.25,
        "lowvol_z": 0.20,
        "liquidity_z": 0.10,
        "value_z": 0.25,
        "quality_z": 0.20,
    }

    score = weighted_composite(frame, weights, min_non_missing=2)

    assert score.notna().all()
    assert math.isclose(score.iloc[0], (1.0 * 0.25 + 0.0 * 0.20) / (0.25 + 0.20))
    assert math.isclose(score.iloc[1], (1.0 * 0.20 + 0.0 * 0.10) / (0.20 + 0.10))
    assert math.isclose(score.iloc[2], (2.0 * 0.25 + 2.0 * 0.10) / (0.25 + 0.10))


def test_weighted_composite_returns_nan_when_min_components_not_met() -> None:
    frame = pd.DataFrame(
        {
            "momentum_z": [1.0],
            "lowvol_z": [pd.NA],
            "liquidity_z": [pd.NA],
        }
    )
    score = weighted_composite(
        frame,
        {"momentum_z": 1.0, "lowvol_z": 1.0, "liquidity_z": 1.0},
        min_non_missing=2,
    )
    assert pd.isna(score.iloc[0])


def test_equal_weight_composite_handles_pd_na() -> None:
    frame = pd.DataFrame({"a": [1.0, pd.NA], "b": [pd.NA, 3.0]})
    out = equal_weight_composite(frame, ["a", "b"])
    assert out.tolist() == [1.0, 3.0]
