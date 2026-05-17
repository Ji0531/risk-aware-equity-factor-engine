"""Baseline portfolio construction for Week 4.

The module intentionally builds simple portfolios before advanced optimizers:
1. equal-weight benchmark,
2. rank-weight long-only tilt using pre-registered signal columns.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.portfolio.constraints import ConstraintDiagnostics, check_long_only_constraints
from src.portfolio.weights import equal_weight, project_long_only_with_cap


@dataclass(frozen=True)
class StrategySpec:
    """Specification for a baseline strategy."""

    name: str
    strategy_type: str
    signal: str | None = None
    max_weight: float = 0.03
    bottom_quantile_zero_weight: bool = True
    bottom_quantile: float = 0.30
    min_names: int = 10


def strategy_specs_from_config(config_items: list[object], default_max_weight: float = 0.03) -> list[StrategySpec]:
    """Parse flexible YAML strategy specifications.

    Accepts either legacy strings, e.g. ``equal_weight``, or dictionaries.
    """
    specs: list[StrategySpec] = []
    for item in config_items:
        if isinstance(item, str):
            if item == "equal_weight":
                specs.append(StrategySpec(name="equal_weight", strategy_type="equal_weight", max_weight=default_max_weight))
            elif item == "rank_weight_long_only":
                specs.append(
                    StrategySpec(
                        name="rank_composite_long_only",
                        strategy_type="rank_weight_long_only",
                        signal="composite_score",
                        max_weight=default_max_weight,
                    )
                )
            else:
                raise ValueError(f"unknown baseline strategy string: {item}")
        elif isinstance(item, dict):
            specs.append(
                StrategySpec(
                    name=str(item.get("name", item.get("type", "strategy"))),
                    strategy_type=str(item.get("type", item.get("strategy_type", "rank_weight_long_only"))),
                    signal=item.get("signal"),
                    max_weight=float(item.get("max_weight", default_max_weight)),
                    bottom_quantile_zero_weight=bool(item.get("bottom_quantile_zero_weight", True)),
                    bottom_quantile=float(item.get("bottom_quantile", 0.30)),
                    min_names=int(item.get("min_names", 10)),
                )
            )
        else:
            raise TypeError(f"strategy config item must be str or dict, got {type(item)!r}")
    return specs


def rank_weight_long_only(
    scores: pd.Series,
    max_weight: float = 0.03,
    bottom_quantile_zero_weight: bool = True,
    bottom_quantile: float = 0.30,
    min_names: int = 10,
) -> pd.Series:
    """Create a long-only rank-weight portfolio from a cross-sectional score.

    Higher score receives higher raw weight. The bottom quantile can be zeroed, but
    the function will keep enough names to satisfy the max-weight cap. This avoids
    hidden infeasibility when a small universe is combined with a tight cap.
    """
    clean = scores.astype(float).replace([np.inf, -np.inf], np.nan).dropna()
    if clean.empty:
        return pd.Series(0.0, index=scores.index, dtype=float)

    n = len(clean)
    required_names = max(min_names, int(np.ceil(1.0 / max_weight)))
    required_names = min(required_names, n)

    if bottom_quantile_zero_weight and n > required_names:
        ranks_pct = clean.rank(method="first", pct=True)
        keep = ranks_pct > bottom_quantile
        if int(keep.sum()) < required_names:
            keep_names = clean.sort_values(ascending=False).head(required_names).index
        else:
            keep_names = clean.index[keep]
    else:
        keep_names = clean.index

    kept_scores = clean.loc[keep_names]
    # Convert ranks to strictly positive raw weights. High score -> larger rank.
    raw = kept_scores.rank(method="first", ascending=True).astype(float)
    if raw.sum() <= 0:
        raw = pd.Series(1.0, index=kept_scores.index)

    projected = project_long_only_with_cap(raw, max_weight=max_weight)
    weights = pd.Series(0.0, index=scores.index, dtype=float)
    weights.loc[projected.index] = projected
    return weights


def build_weights_for_signal_date(
    signal_frame: pd.DataFrame,
    spec: StrategySpec,
    previous_weights: pd.Series | None = None,
) -> tuple[pd.Series, ConstraintDiagnostics]:
    """Build target weights for one signal date and return diagnostics."""
    if "security_id" not in signal_frame.columns:
        raise ValueError("signal_frame must include security_id")
    frame = signal_frame.copy()
    frame["security_id"] = frame["security_id"].astype(str)
    frame = frame.drop_duplicates("security_id").set_index("security_id")

    if spec.strategy_type == "equal_weight":
        weights = equal_weight(frame.index, max_weight=spec.max_weight)
    elif spec.strategy_type == "rank_weight_long_only":
        if not spec.signal:
            raise ValueError(f"strategy {spec.name} requires a signal column")
        if spec.signal not in frame.columns:
            raise ValueError(f"signal column not found: {spec.signal}")
        weights = rank_weight_long_only(
            frame[spec.signal],
            max_weight=spec.max_weight,
            bottom_quantile_zero_weight=spec.bottom_quantile_zero_weight,
            bottom_quantile=spec.bottom_quantile,
            min_names=spec.min_names,
        )
        weights = weights[weights > 0]
    else:
        raise ValueError(f"unknown strategy type: {spec.strategy_type}")

    previous = previous_weights if previous_weights is not None else pd.Series(dtype=float)
    diagnostics = check_long_only_constraints(
        weights=weights,
        min_weight=0.0,
        max_weight=spec.max_weight,
        previous_weights=previous,
    )
    return weights, diagnostics
