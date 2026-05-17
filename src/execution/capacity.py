"""Capacity curve utilities."""

from __future__ import annotations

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
