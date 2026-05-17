"""Capacity curve utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd


def net_alpha_bps(
    gross_alpha_bps: float,
    linear_bps: float,
    spread_bps: float,
    impact_bps: float,
    fee_bps: float = 0.0,
    buffer_bps: float = 25.0,
) -> float:
    """Compute capacity-adjusted net alpha in basis points."""
    return gross_alpha_bps - linear_bps - spread_bps - impact_bps - fee_bps - buffer_bps


def capacity_curve(
    aum_grid: list[float],
    gross_alpha_bps: float,
    linear_bps: float,
    spread_bps: float,
    impact_bps_at_10m: float,
    fee_bps: float = 0.0,
    buffer_bps: float = 25.0,
) -> pd.DataFrame:
    """Create simple AUM capacity curve with square-root impact scaling."""
    rows = []
    for aum in aum_grid:
        scale = (aum / 10_000_000.0) ** 0.5
        impact_bps = impact_bps_at_10m * scale
        rows.append(
            {
                "aum": aum,
                "gross_alpha_bps": gross_alpha_bps,
                "linear_bps": linear_bps,
                "spread_bps": spread_bps,
                "impact_bps": impact_bps,
                "net_alpha_bps": net_alpha_bps(
                    gross_alpha_bps, linear_bps, spread_bps, impact_bps, fee_bps, buffer_bps
                ),
            }
        )
    return pd.DataFrame(rows)


def capacity_curve_from_observed_costs(
    aum_grid: list[float] | tuple[float, ...],
    reference_aum: float,
    gross_alpha_bps: float,
    linear_bps: float,
    spread_bps: float,
    impact_bps_at_reference_aum: float,
    fee_bps: float = 0.0,
    buffer_bps: float = 25.0,
) -> pd.DataFrame:
    """Capacity curve where nonlinear impact scales with sqrt(AUM/reference_AUM)."""
    rows = []
    for aum in aum_grid:
        scale = np.sqrt(float(aum) / float(reference_aum)) if reference_aum > 0 else np.nan
        impact_bps = float(impact_bps_at_reference_aum) * scale
        rows.append(
            {
                "aum": float(aum),
                "gross_alpha_bps": float(gross_alpha_bps),
                "linear_bps": float(linear_bps),
                "spread_bps": float(spread_bps),
                "impact_bps": float(impact_bps),
                "fee_bps": float(fee_bps),
                "buffer_bps": float(buffer_bps),
                "net_alpha_bps": net_alpha_bps(
                    gross_alpha_bps,
                    linear_bps,
                    spread_bps,
                    impact_bps,
                    fee_bps=fee_bps,
                    buffer_bps=buffer_bps,
                ),
            }
        )
    return pd.DataFrame(rows)


def summarize_capacity(curve: pd.DataFrame, threshold_bps: float = 100.0) -> dict[str, float]:
    """Summarize break-even and practical capacity from a capacity curve."""
    if curve.empty:
        return {
            "break_even_aum": float("nan"),
            "practical_aum_at_threshold": float("nan"),
            "threshold_bps": float(threshold_bps),
        }
    nonnegative = curve.loc[curve["net_alpha_bps"] >= 0, "aum"]
    practical = curve.loc[curve["net_alpha_bps"] >= threshold_bps, "aum"]
    return {
        "break_even_aum": float(nonnegative.max()) if not nonnegative.empty else float("nan"),
        "practical_aum_at_threshold": float(practical.max()) if not practical.empty else float("nan"),
        "threshold_bps": float(threshold_bps),
    }
