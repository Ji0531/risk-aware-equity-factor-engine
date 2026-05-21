from __future__ import annotations

from pathlib import Path
import pandas as pd


REGISTRY = Path("data/processed/experiments/experiment_registry.csv")
OUT_DIR = Path("data/processed/experiments")
DOCS_DIR = Path("docs")


def md_table(df: pd.DataFrame, max_rows: int | None = None) -> str:
    if df.empty:
        return "_No rows._"

    show = df.copy()
    if max_rows is not None:
        show = show.head(max_rows)

    for col in show.columns:
        if pd.api.types.is_float_dtype(show[col]):
            show[col] = show[col].map(lambda x: "" if pd.isna(x) else f"{x:.6g}")
        else:
            show[col] = show[col].astype(str)

    cols = list(show.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join(["---"] * len(cols)) + " |",
    ]

    for _, row in show.iterrows():
        vals = [str(row[c]).replace("|", "\\|") for c in cols]
        lines.append("| " + " | ".join(vals) + " |")

    if max_rows is not None and len(df) > max_rows:
        lines.append(f"\n_Showing first {max_rows} of {len(df)} rows._")

    return "\n".join(lines)


def pick_row(df: pd.DataFrame, experiment: str, strategy: str, cost_tier: str = "gross") -> pd.Series | None:
    row = df[
        (df["experiment"] == experiment)
        & (df["strategy"] == strategy)
        & (df["cost_tier"] == cost_tier)
    ]
    if row.empty:
        return None
    return row.iloc[0]


def main() -> None:
    if not REGISTRY.exists():
        raise SystemExit(f"Missing registry: {REGISTRY}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    reg = pd.read_csv(REGISTRY)
    gross = reg[reg["cost_tier"] == "gross"].copy()

    required_cols = {
        "experiment",
        "strategy",
        "cost_tier",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "ending_wealth",
        "acceptance_passed",
    }
    missing = sorted(required_cols.difference(reg.columns))
    if missing:
        raise SystemExit(f"Registry is missing required columns: {missing}")

    # Key experiment groups
    full_period_variants = [
        "base",
        "no_quality",
        "quality_flip",
        "lowvol_value",
        "quality_no_leverage",
        "profitability_only",
    ]

    subperiods = ["2010_2014", "2015_2019", "2020_2024"]

    composite_strategy = "wrds_rank_composite_long_only"
    quality_strategy = "wrds_rank_quality_long_only"
    lowvol_strategy = "wrds_rank_lowvol_long_only"
    value_strategy = "wrds_rank_value_long_only"

    # 1. Overall best rows
    top_by_sharpe = gross.sort_values("sharpe", ascending=False).head(20)
    top_by_return = gross.sort_values("annualized_return", ascending=False).head(20)

    # 2. Full-period composite comparison
    full_composite = gross[
        (gross["experiment"].isin(full_period_variants))
        & (gross["strategy"] == composite_strategy)
    ].copy().sort_values("sharpe", ascending=False)

    # 3. Full-period quality/profitability comparison
    full_quality = gross[
        (gross["experiment"].isin(full_period_variants))
        & (gross["strategy"] == quality_strategy)
    ].copy().sort_values("sharpe", ascending=False)

    # 4. Best single factor on base
    base_gross = gross[gross["experiment"] == "base"].copy()
    base_best = base_gross.sort_values("sharpe", ascending=False).head(10)

    # 5. Subperiod best strategy
    subperiod_best = (
        gross[gross["experiment"].isin(subperiods)]
        .sort_values(["experiment", "sharpe"], ascending=[True, False])
        .groupby("experiment")
        .head(1)
    )

    # 6. Composite variants by subperiod
    rows = []
    variant_prefixes = [
        ("base", ""),
        ("lowvol_value", "lowvol_value_"),
        ("quality_no_leverage", "quality_no_leverage_"),
        ("profitability_only", "profitability_only_"),
    ]

    for period in subperiods:
        for label, prefix in variant_prefixes:
            exp = period if label == "base" else f"{prefix}{period}"
            row = pick_row(gross, exp, composite_strategy)
            if row is None:
                continue
            rows.append(
                {
                    "period": period,
                    "variant": label,
                    "experiment": exp,
                    "annualized_return": row["annualized_return"],
                    "annualized_volatility": row["annualized_volatility"],
                    "sharpe": row["sharpe"],
                    "max_drawdown": row["max_drawdown"],
                    "ending_wealth": row["ending_wealth"],
                    "acceptance_passed": row["acceptance_passed"],
                }
            )

    subperiod_composites = pd.DataFrame(rows).sort_values(["period", "sharpe"], ascending=[True, False])

    # 7. Quality variants by subperiod
    q_rows = []
    q_variant_prefixes = [
        ("base_quality", ""),
        ("quality_no_leverage", "quality_no_leverage_"),
        ("profitability_only", "profitability_only_"),
    ]

    for period in subperiods:
        for label, prefix in q_variant_prefixes:
            exp = period if label == "base_quality" else f"{prefix}{period}"
            row = pick_row(gross, exp, quality_strategy)
            if row is None:
                continue
            q_rows.append(
                {
                    "period": period,
                    "variant": label,
                    "experiment": exp,
                    "annualized_return": row["annualized_return"],
                    "annualized_volatility": row["annualized_volatility"],
                    "sharpe": row["sharpe"],
                    "max_drawdown": row["max_drawdown"],
                    "ending_wealth": row["ending_wealth"],
                    "acceptance_passed": row["acceptance_passed"],
                }
            )

    subperiod_quality = pd.DataFrame(q_rows).sort_values(["period", "sharpe"], ascending=[True, False])

    # 8. Decision matrix
    decision_rows = []

    def add_decision(category: str, winner: str, evidence: str, caveat: str) -> None:
        decision_rows.append(
            {
                "category": category,
                "winner_or_status": winner,
                "evidence": evidence,
                "caveat": caveat,
            }
        )

    best_single = base_best.iloc[0]
    add_decision(
        "Best full-period single-factor Sharpe",
        f"{best_single['strategy']}",
        f"Sharpe={best_single['sharpe']:.3f}, return={best_single['annualized_return']:.3f}, DD={best_single['max_drawdown']:.3f}",
        "Historical diagnostic only; not a live-trading claim.",
    )

    if not full_composite.empty:
        best_comp = full_composite.iloc[0]
        add_decision(
            "Best full-period composite by Sharpe",
            f"{best_comp['experiment']}",
            f"Sharpe={best_comp['sharpe']:.3f}, return={best_comp['annualized_return']:.3f}, DD={best_comp['max_drawdown']:.3f}",
            "Compare with return/wealth objectives; Sharpe is not the only objective.",
        )

        best_comp_return = full_composite.sort_values("annualized_return", ascending=False).iloc[0]
        add_decision(
            "Best full-period composite by return",
            f"{best_comp_return['experiment']}",
            f"Return={best_comp_return['annualized_return']:.3f}, Sharpe={best_comp_return['sharpe']:.3f}, DD={best_comp_return['max_drawdown']:.3f}",
            "Higher return may come with higher volatility/drawdown.",
        )

    if not full_quality.empty:
        best_q = full_quality.iloc[0]
        add_decision(
            "Best full-period quality replacement",
            f"{best_q['experiment']}",
            f"Quality-only Sharpe={best_q['sharpe']:.3f}, return={best_q['annualized_return']:.3f}, DD={best_q['max_drawdown']:.3f}",
            "Still needs sector/size-neutral checks before stronger claims.",
        )

    if not subperiod_composites.empty:
        winners = (
            subperiod_composites
            .sort_values(["period", "sharpe"], ascending=[True, False])
            .groupby("period")
            .head(1)
        )
        add_decision(
            "Best composite by subperiod",
            ", ".join(f"{r.period}: {r.variant}" for r in winners.itertuples()),
            "Subperiod winners selected by gross Sharpe.",
            "Different regimes prefer different composites.",
        )

    if not subperiod_quality.empty:
        q_winners = (
            subperiod_quality
            .sort_values(["period", "sharpe"], ascending=[True, False])
            .groupby("period")
            .head(1)
        )
        add_decision(
            "Best quality variant by subperiod",
            ", ".join(f"{r.period}: {r.variant}" for r in q_winners.itertuples()),
            "Quality/profitability variants selected by gross Sharpe.",
            "Validate with neutralization and cost sensitivity.",
        )

    decision = pd.DataFrame(decision_rows)

    # Save tables
    top_by_sharpe.to_csv(OUT_DIR / "final_top_by_sharpe.csv", index=False)
    top_by_return.to_csv(OUT_DIR / "final_top_by_return.csv", index=False)
    full_composite.to_csv(OUT_DIR / "final_full_period_composite_comparison.csv", index=False)
    full_quality.to_csv(OUT_DIR / "final_full_period_quality_comparison.csv", index=False)
    subperiod_best.to_csv(OUT_DIR / "final_subperiod_best.csv", index=False)
    subperiod_composites.to_csv(OUT_DIR / "final_subperiod_composite_comparison.csv", index=False)
    subperiod_quality.to_csv(OUT_DIR / "final_subperiod_quality_comparison.csv", index=False)
    decision.to_csv(OUT_DIR / "final_decision_matrix.csv", index=False)

    report = []
    report.append("# Final WRDS Experiment Synthesis")
    report.append("")
    report.append("This report uses aggregate experiment-registry metrics only.")
    report.append("It does not contain raw WRDS licensed rows.")
    report.append("It is not investment advice, not a market-beating claim, and not a live-trading claim.")
    report.append("")
    report.append("## Registry status")
    report.append("")
    report.append(f"- Registry rows: `{len(reg)}`")
    report.append(f"- Experiments: `{reg['experiment'].nunique()}`")
    report.append(f"- Acceptance values: `{sorted(reg['acceptance_passed'].dropna().unique())}`")
    report.append("")
    report.append("## Decision matrix")
    report.append("")
    report.append(md_table(decision))
    report.append("")
    report.append("## Full-period composite comparison")
    report.append("")
    report.append(md_table(full_composite[[
        "experiment",
        "strategy",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "ending_wealth",
        "acceptance_passed",
    ]]))
    report.append("")
    report.append("## Full-period quality/profitability comparison")
    report.append("")
    report.append(md_table(full_quality[[
        "experiment",
        "strategy",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "ending_wealth",
        "acceptance_passed",
    ]]))
    report.append("")
    report.append("## Subperiod best strategy")
    report.append("")
    report.append(md_table(subperiod_best[[
        "experiment",
        "strategy",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "ending_wealth",
        "acceptance_passed",
    ]]))
    report.append("")
    report.append("## Subperiod composite comparison")
    report.append("")
    report.append(md_table(subperiod_composites))
    report.append("")
    report.append("## Subperiod quality/profitability comparison")
    report.append("")
    report.append(md_table(subperiod_quality))
    report.append("")
    report.append("## Top rows by Sharpe")
    report.append("")
    report.append(md_table(top_by_sharpe[[
        "experiment",
        "strategy",
        "cost_tier",
        "annualized_return",
        "annualized_volatility",
        "sharpe",
        "max_drawdown",
        "ending_wealth",
        "acceptance_passed",
    ]], max_rows=20))
    report.append("")
    report.append("## Interpretation summary")
    report.append("")
    report.append("- Low-vol remains the strongest full-period single-factor Sharpe signal.")
    report.append("- Value remains the strongest absolute-return/ending-wealth factor, with larger drawdown.")
    report.append("- Original quality was weak because the leverage penalty worked against the observed IC direction.")
    report.append("- Profitability-only is the strongest quality replacement in the tested full-period and subperiod diagnostics.")
    report.append("- Lowvol-value is the best full-period composite by Sharpe, especially strong in 2010–2019.")
    report.append("- Profitability-only composite is stronger in the 2020–2024 regime than lowvol-value, but with drawdown caveats.")
    report.append("- All findings are aggregate historical diagnostics, not investment advice.")
    report.append("")

    out_report = DOCS_DIR / "final_wrds_experiment_synthesis.md"
    out_report.write_text("\n".join(report), encoding="utf-8")

    print("Final experiment synthesis complete.")
    print(f"  report: {out_report}")
    print(f"  decision_matrix: {OUT_DIR / 'final_decision_matrix.csv'}")
    print(f"  full_composite: {OUT_DIR / 'final_full_period_composite_comparison.csv'}")
    print(f"  subperiod_composites: {OUT_DIR / 'final_subperiod_composite_comparison.csv'}")
    print(f"  registry_rows: {len(reg)}")
    print(f"  experiments: {reg['experiment'].nunique()}")


if __name__ == "__main__":
    main()
