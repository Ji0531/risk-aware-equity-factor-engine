"""Weight construction and projection utilities for long-only baseline portfolios."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd


def _as_float_series(values: pd.Series) -> pd.Series:
    series = values.astype(float).replace([np.inf, -np.inf], np.nan)
    return series.dropna()


def project_long_only_with_cap(
    raw_weights: pd.Series,
    max_weight: float = 0.03,
    min_weight: float = 0.0,
    tolerance: float = 1e-10,
) -> pd.Series:
    """Project non-negative weights to a fully invested long-only vector with a cap.

    This deterministic projection is designed for baseline research portfolios, not for
    solving a general quadratic program. It preserves the relative order of uncapped
    names while iteratively redistributing excess mass from capped names.
    """
    if max_weight <= 0:
        raise ValueError("max_weight must be positive")
    if min_weight < 0:
        raise ValueError("min_weight must be non-negative")

    raw = raw_weights.astype(float).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    raw = raw.clip(lower=0.0)
    n = len(raw)
    if n == 0:
        return raw
    if n * max_weight + tolerance < 1.0:
        raise ValueError(
            f"infeasible long-only cap: {n} names * max_weight {max_weight:.4f} < 1"
        )

    active = raw.index[raw > 0]
    if len(active) == 0:
        raw = pd.Series(1.0, index=raw.index)
        active = raw.index

    weights = pd.Series(0.0, index=raw.index, dtype=float)
    remaining_index = pd.Index(active)
    remaining_mass = 1.0

    while len(remaining_index) > 0:
        if len(remaining_index) * max_weight + tolerance < remaining_mass:
            # More names are required to satisfy the cap. Bring in currently zero names.
            zero_candidates = raw.index.difference(weights.index[weights > 0].union(remaining_index))
            if len(zero_candidates) == 0:
                raise ValueError("cannot satisfy max_weight cap with available names")
            needed = math.ceil((remaining_mass - len(remaining_index) * max_weight) / max_weight)
            add = list(zero_candidates[: max(1, needed)])
            remaining_index = remaining_index.append(pd.Index(add))
            raw.loc[add] = raw.loc[remaining_index].replace(0.0, np.nan).mean()
            raw = raw.fillna(1.0)

        denominator = float(raw.loc[remaining_index].sum())
        if denominator <= 0:
            candidate = pd.Series(remaining_mass / len(remaining_index), index=remaining_index)
        else:
            candidate = raw.loc[remaining_index] / denominator * remaining_mass

        capped = candidate[candidate > max_weight + tolerance]
        if capped.empty:
            weights.loc[remaining_index] = candidate
            break

        weights.loc[capped.index] = max_weight
        remaining_mass -= max_weight * len(capped)
        remaining_index = remaining_index.difference(capped.index)

        if remaining_mass <= tolerance:
            break

    weights = weights.clip(lower=min_weight, upper=max_weight)
    total = float(weights.sum())
    if total <= 0:
        raise ValueError("projection produced zero total weight")

    # A final tiny renormalization may violate the cap by numerical noise. If it would
    # materially violate the cap, rerun from equal weights over all names.
    weights = weights / total
    if float(weights.max()) > max_weight + 1e-8:
        equal_raw = pd.Series(1.0, index=raw.index)
        return project_long_only_with_cap(equal_raw, max_weight=max_weight, min_weight=min_weight)
    return weights


def equal_weight(security_ids: list[str] | pd.Index, max_weight: float | None = None) -> pd.Series:
    """Create an equal-weight long-only portfolio."""
    index = pd.Index(security_ids, dtype="object")
    if len(index) == 0:
        return pd.Series(dtype=float)
    raw = pd.Series(1.0, index=index, dtype=float)
    if max_weight is None:
        return raw / raw.sum()
    return project_long_only_with_cap(raw, max_weight=max_weight)


def one_way_turnover(previous: pd.Series, target: pd.Series) -> float:
    """Return one-way turnover, defined as 0.5 * sum(abs(delta weights))."""
    all_names = previous.index.union(target.index)
    prev = previous.reindex(all_names).fillna(0.0)
    targ = target.reindex(all_names).fillna(0.0)
    return float(0.5 * (targ - prev).abs().sum())
