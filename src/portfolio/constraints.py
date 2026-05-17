"""Portfolio constraint diagnostics."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ConstraintDiagnostics:
    fully_invested_error: float
    max_weight_breach: float
    min_weight_breach: float
    turnover: float | None = None


def check_long_only_constraints(
    weights: pd.Series,
    min_weight: float = 0.0,
    max_weight: float = 0.03,
    previous_weights: pd.Series | None = None,
) -> ConstraintDiagnostics:
    """Return basic long-only constraint diagnostics."""
    fully_invested_error = abs(float(weights.sum()) - 1.0)
    max_breach = max(0.0, float(weights.max()) - max_weight)
    min_breach = max(0.0, min_weight - float(weights.min()))
    turnover = None
    if previous_weights is not None:
        aligned_prev = previous_weights.reindex(weights.index).fillna(0.0)
        turnover = float((weights - aligned_prev).abs().sum())
    return ConstraintDiagnostics(fully_invested_error, max_breach, min_breach, turnover)
