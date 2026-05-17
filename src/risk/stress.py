"""Stress scenario utilities for risk reporting."""

from __future__ import annotations

import numpy as np
import pandas as pd

FACTOR_COLUMNS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom")

DEFAULT_FACTOR_SHOCKS: dict[str, dict[str, float]] = {
    "equity_crash": {"mkt_rf": -0.20, "smb": -0.02, "hml": 0.00, "rmw": 0.00, "cma": 0.00, "mom": 0.00},
    "momentum_crash": {"mkt_rf": 0.06, "smb": 0.00, "hml": -0.02, "rmw": 0.00, "cma": 0.00, "mom": -0.20},
    "credit_liquidity_stress": {"mkt_rf": -0.10, "smb": -0.04, "hml": -0.02, "rmw": -0.02, "cma": 0.02, "mom": 0.02},
}

DEFAULT_SECTOR_SHOCKS: dict[str, float] = {
    "Information Technology": -0.10,
    "Communication Services": -0.10,
    "Consumer Discretionary": -0.09,
    "Financials": -0.08,
    "Industrials": -0.08,
    "Materials": -0.08,
    "Energy": -0.07,
    "Health Care": -0.05,
    "Consumer Staples": -0.04,
    "Utilities": -0.04,
    "Real Estate": -0.09,
    "Unknown": -0.08,
}


def factor_stress_losses(attribution: pd.DataFrame, *, shocks: dict[str, dict[str, float]] | None = None) -> pd.DataFrame:
    """Apply factor shock scenarios to full-sample factor betas."""
    if attribution.empty:
        return pd.DataFrame()
    shocks = shocks or DEFAULT_FACTOR_SHOCKS
    rows: list[dict[str, object]] = []
    for _, row in attribution.iterrows():
        for scenario, shock in shocks.items():
            scenario_return = 0.0
            for factor in FACTOR_COLUMNS:
                beta = float(row.get(f"beta_{factor}", 0.0) or 0.0)
                scenario_return += beta * float(shock.get(factor, 0.0))
            rows.append(
                {
                    "run_id": row.get("run_id"),
                    "strategy": row.get("strategy"),
                    "cost_tier": row.get("cost_tier"),
                    "scenario": scenario,
                    "scenario_return": scenario_return,
                    "scenario_loss": -scenario_return,
                    "primary_driver": "factor_betas",
                }
            )
    return pd.DataFrame(rows)


def sector_stress_losses(
    sector_exposure_latest: pd.DataFrame,
    *,
    sector_shocks: dict[str, float] | None = None,
    scenario_name: str = "rate_sector_shock",
) -> pd.DataFrame:
    """Apply simple sector-specific shocks to latest sector exposures."""
    if sector_exposure_latest.empty:
        return pd.DataFrame()
    sector_shocks = sector_shocks or DEFAULT_SECTOR_SHOCKS
    rows: list[dict[str, object]] = []
    for run_id, group in sector_exposure_latest.groupby("run_id", sort=True):
        scenario_return = 0.0
        for _, row in group.iterrows():
            scenario_return += float(row.get("sector_weight", 0.0) or 0.0) * float(
                sector_shocks.get(str(row.get("sector", "Unknown")), sector_shocks.get("Unknown", -0.08))
            )
        rows.append(
            {
                "run_id": run_id,
                "strategy": group.get("strategy", pd.Series([None])).iloc[0] if "strategy" in group else None,
                "cost_tier": group.get("cost_tier", pd.Series([None])).iloc[0] if "cost_tier" in group else None,
                "scenario": scenario_name,
                "scenario_return": scenario_return,
                "scenario_loss": -scenario_return,
                "primary_driver": "latest_sector_exposure",
            }
        )
    return pd.DataFrame(rows)


def correlation_breakdown_losses(performance_summary: pd.DataFrame, *, sigma_multiple: float = 2.0) -> pd.DataFrame:
    """Approximate one-month loss if diversification fails and volatility spikes."""
    if performance_summary.empty:
        return pd.DataFrame()
    rows: list[dict[str, object]] = []
    for _, row in performance_summary.iterrows():
        ann_vol = float(row.get("annualized_volatility", np.nan))
        if np.isnan(ann_vol):
            continue
        scenario_return = -sigma_multiple * ann_vol / np.sqrt(12.0)
        rows.append(
            {
                "run_id": row.get("run_id"),
                "strategy": row.get("strategy"),
                "cost_tier": row.get("cost_tier"),
                "scenario": "correlation_breakdown",
                "scenario_return": scenario_return,
                "scenario_loss": -scenario_return,
                "primary_driver": "volatility_shock",
            }
        )
    return pd.DataFrame(rows)
