from __future__ import annotations

import sys
from pathlib import Path

# Allow running this file directly:
#   python scripts/run_quality_component_audit.py
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd

from src.signals.diagnostics import run_signal_diagnostics
from src.signals.preprocess import cross_sectional_zscore, winsorize_series
from src.signals.wrds_value_quality_pipeline import (
    asof_join_fundamentals_to_signals,
    build_wrds_price_signal_frame,
    load_wrds_signal_config,
    monthly_market_caps,
    read_wrds_fundamentals_pti,
)


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    den = pd.to_numeric(den, errors="coerce").replace(0, np.nan)
    out = pd.to_numeric(num, errors="coerce") / den
    return out.replace([np.inf, -np.inf], np.nan)


def _z_by_date(
    frame: pd.DataFrame,
    raw_col: str,
    out_col: str,
    lower: float,
    upper: float,
    flip: bool = False,
) -> pd.DataFrame:
    pieces: list[pd.DataFrame] = []

    for _, g in frame.groupby("signal_date", sort=True):
        local = g.copy()
        clipped = winsorize_series(local[raw_col], lower=lower, upper=upper)
        z = cross_sectional_zscore(clipped)
        local[out_col] = -z if flip else z
        pieces.append(local)

    if not pieces:
        out = frame.copy()
        out[out_col] = pd.NA
        return out

    return pd.concat(pieces, ignore_index=True)


def _markdown_table(frame: pd.DataFrame) -> str:
    """Small markdown table helper that avoids optional tabulate dependency."""
    if frame.empty:
        return "_No rows._"

    display = frame.copy()
    for col in display.columns:
        if pd.api.types.is_float_dtype(display[col]):
            display[col] = display[col].map(lambda x: "" if pd.isna(x) else f"{x:.6g}")
        else:
            display[col] = display[col].astype(str)

    cols = list(display.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]

    for _, row in display.iterrows():
        values = [str(row[col]).replace("|", "\\|") for col in cols]
        lines.append("| " + " | ".join(values) + " |")

    return "\n".join(lines)


def main() -> None:
    db_path = Path("data/processed/research.duckdb")
    config_path = Path("configs/wrds_signals.yaml")
    output_dir = Path("data/processed/quality_component_audit")
    output_dir.mkdir(parents=True, exist_ok=True)

    if not db_path.exists():
        raise SystemExit(f"Missing DB: {db_path}")
    if not config_path.exists():
        raise SystemExit(f"Missing config: {config_path}")

    cfg = load_wrds_signal_config(config_path)
    lower, upper = cfg.get("preprocessing", {}).get("winsorize_quantiles", [0.01, 0.99])

    print("Building WRDS quality component audit panel...")
    print(f"  db_path: {db_path}")
    print(f"  config: {config_path}")

    signals, prices = build_wrds_price_signal_frame(db_path, cfg)
    fundamentals = read_wrds_fundamentals_pti(db_path, cfg)
    market_caps = monthly_market_caps(prices, cfg)

    joined = asof_join_fundamentals_to_signals(signals, fundamentals, market_caps)

    required = {
        "security_id",
        "signal_date",
        "gross_profit",
        "total_assets",
        "accruals",
        "leverage",
    }
    missing = sorted(required.difference(joined.columns))
    if missing:
        raise SystemExit(f"Missing required columns after join: {missing}")

    joined["gp_raw"] = _safe_div(joined["gross_profit"], joined["total_assets"])
    joined["accruals_scaled_raw"] = _safe_div(joined["accruals"], joined["total_assets"])
    joined["leverage_raw"] = (
        pd.to_numeric(joined["leverage"], errors="coerce")
        .replace([np.inf, -np.inf], np.nan)
    )

    # Transparent baseline:
    # quality = gross profitability - accruals_scaled - leverage
    joined["quality_formula_raw"] = (
        joined["gp_raw"] - joined["accruals_scaled_raw"] - joined["leverage_raw"]
    ).replace([np.inf, -np.inf], np.nan)

    # Variant to test whether leverage is the weak component.
    joined["quality_no_leverage_raw"] = (
        joined["gp_raw"] - joined["accruals_scaled_raw"]
    ).replace([np.inf, -np.inf], np.nan)

    audit = joined[
        [
            "security_id",
            "signal_date",
            "gp_raw",
            "accruals_scaled_raw",
            "leverage_raw",
            "quality_formula_raw",
            "quality_no_leverage_raw",
        ]
    ].copy()

    # Higher gross profitability is expected to be good.
    audit = _z_by_date(audit, "gp_raw", "gross_profitability_z", lower, upper, flip=False)

    # For accruals and leverage, keep both raw direction and "good" direction.
    # good_z means lower is better.
    audit = _z_by_date(audit, "accruals_scaled_raw", "accruals_raw_z", lower, upper, flip=False)
    audit = _z_by_date(audit, "accruals_scaled_raw", "accruals_good_z", lower, upper, flip=True)

    audit = _z_by_date(audit, "leverage_raw", "leverage_raw_z", lower, upper, flip=False)
    audit = _z_by_date(audit, "leverage_raw", "leverage_good_z", lower, upper, flip=True)

    audit = _z_by_date(audit, "quality_formula_raw", "quality_formula_z", lower, upper, flip=False)
    audit = _z_by_date(audit, "quality_no_leverage_raw", "quality_no_leverage_z", lower, upper, flip=False)

    signal_cols = [
        "gross_profitability_z",
        "accruals_raw_z",
        "accruals_good_z",
        "leverage_raw_z",
        "leverage_good_z",
        "quality_formula_z",
        "quality_no_leverage_z",
    ]

    print("Running IC diagnostics...")
    result = run_signal_diagnostics(
        audit[["security_id", "signal_date", *signal_cols]],
        prices,
        output_dir=output_dir,
        signal_cols=signal_cols,
        horizons_months=[1, 3, 6, 12],
        min_names_for_spread=20,
    )

    coverage = pd.DataFrame(
        [
            {
                "signal": col,
                "non_missing": int(audit[col].notna().sum()),
                "coverage": float(audit[col].notna().mean()),
            }
            for col in signal_cols
        ]
    )

    summary = result.ic_summary.copy()

    coverage.to_csv(output_dir / "quality_component_coverage.csv", index=False)
    summary.to_csv(output_dir / "quality_component_ic_summary.csv", index=False)

    rank_summary = (
        summary.groupby("signal", as_index=False)
        .agg(
            avg_rank_ic=("rank_ic_mean", "mean"),
            avg_rank_ic_t=("rank_ic_t_stat", "mean"),
            avg_hit_rate=("rank_ic_hit_rate", "mean"),
        )
        .sort_values("avg_rank_ic", ascending=False)
    )

    by_12m = (
        summary[summary["horizon_months"] == 12]
        .sort_values("rank_ic_mean", ascending=False)
        .copy()
    )

    report_lines = [
        "# Quality Component Audit",
        "",
        "This report uses aggregate diagnostics only.",
        "Do not publish row-level WRDS-derived outputs.",
        "",
        "## Average rank IC by component",
        "",
        _markdown_table(rank_summary),
        "",
        "## 12-month rank IC by component",
        "",
        _markdown_table(
            by_12m[
                [
                    "signal",
                    "horizon_months",
                    "rank_ic_mean",
                    "rank_ic_t_stat",
                    "rank_ic_hit_rate",
                    "n_dates",
                    "avg_names",
                ]
            ]
        ),
        "",
        "## Coverage",
        "",
        _markdown_table(coverage),
        "",
        "## Interpretation guide",
        "",
        "- `gross_profitability_z`: higher gross profitability treated as better.",
        "- `accruals_good_z`: lower accruals treated as better.",
        "- `leverage_good_z`: lower leverage treated as better.",
        "- `quality_formula_z`: transparent formula = gross profitability - accruals - leverage.",
        "- `quality_no_leverage_z`: removes leverage to test whether leverage is the weak component.",
        "",
        "## Publication warning",
        "",
        "The CSV diagnostic panel may contain WRDS-derived security-level rows.",
        "Do not publish the row-level panel. Publish only aggregate summaries and plots unless your license allows otherwise.",
        "",
    ]

    report_path = output_dir / "quality_component_audit_report.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    print("Quality component audit complete.")
    print(f"  output_dir: {output_dir}")
    print(f"  report: {report_path}")
    print(f"  ic_summary: {output_dir / 'quality_component_ic_summary.csv'}")
    print(f"  coverage: {output_dir / 'quality_component_coverage.csv'}")
    print("  row-level diagnostic panel may contain WRDS-derived security-level data; do not publish it.")


if __name__ == "__main__":
    main()
