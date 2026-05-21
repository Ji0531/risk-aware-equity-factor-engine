#!/usr/bin/env python
"""Create first-round WRDS experiment config templates.

These templates are designed for controlled follow-up experiments after the
base WRDS production run. They do not execute WRDS queries.
"""

from __future__ import annotations

import argparse
import copy
from pathlib import Path

import yaml


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def write_yaml(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(obj, sort_keys=False), encoding="utf-8")


def make_no_quality_signal(base: dict) -> dict:
    cfg = copy.deepcopy(base)
    cfg["preprocessing"]["minimum_non_missing_components"] = 2
    comps = cfg["components"]
    comps["momentum_12_1"]["weight"] = 0.25
    comps["lowvol"]["weight"] = 0.35
    comps["liquidity"]["weight"] = 0.10
    comps["value"]["weight"] = 0.30
    comps["quality"]["enabled"] = False
    comps["quality"]["weight"] = 0.0
    cfg["diagnostics"]["output_dir"] = "data/processed/experiments/no_quality/signals"
    cfg["composite"]["rationale"] = "No-quality diagnostic composite; declared weights only."
    return cfg


def make_lowvol_value_signal(base: dict) -> dict:
    cfg = copy.deepcopy(base)
    cfg["preprocessing"]["minimum_non_missing_components"] = 2
    comps = cfg["components"]
    comps["momentum_12_1"]["weight"] = 0.10
    comps["lowvol"]["weight"] = 0.45
    comps["liquidity"]["weight"] = 0.10
    comps["value"]["weight"] = 0.35
    comps["quality"]["enabled"] = False
    comps["quality"]["weight"] = 0.0
    cfg["diagnostics"]["output_dir"] = "data/processed/experiments/lowvol_value/signals"
    cfg["composite"]["rationale"] = "Low-vol/value diagnostic composite; declared weights only."
    return cfg


def portfolio_base_for_experiment(base: dict, experiment: str) -> dict:
    cfg = copy.deepcopy(base)
    cfg["paths"]["db_path"] = f"data/processed/experiments/{experiment}/research.duckdb"
    cfg["paths"]["output_dir"] = f"data/processed/experiments/{experiment}/portfolio_risk"
    return cfg


def make_no_quality_portfolio(base: dict) -> dict:
    return portfolio_base_for_experiment(base, "no_quality")


def make_lowvol_value_portfolio(base: dict) -> dict:
    return portfolio_base_for_experiment(base, "lowvol_value")


def make_top10_portfolio(base: dict) -> dict:
    cfg = portfolio_base_for_experiment(base, "top10")
    cfg["paths"]["db_path"] = "data/processed/research.duckdb"
    cfg["portfolio"]["top_fraction"] = 0.10
    cfg["portfolio"]["max_weight"] = 0.03
    return cfg


def make_cost2x_portfolio(base: dict) -> dict:
    cfg = portfolio_base_for_experiment(base, "cost_2x")
    cfg["paths"]["db_path"] = "data/processed/research.duckdb"
    exe = cfg["execution"]
    for key in ["linear_cost_bps", "spread_cost_bps", "impact_cost_bps_per_one_way_turnover", "capacity_adjusted_extra_bps_per_one_way_turnover"]:
        exe[key] = float(exe[key]) * 2.0
    return cfg


def make_liquidity_only_portfolio(base: dict) -> dict:
    cfg = portfolio_base_for_experiment(base, "liquidity_only")
    cfg["paths"]["db_path"] = "data/processed/research.duckdb"
    strategies = cfg["portfolio"].setdefault("strategies", [])
    if not any(s.get("name") == "wrds_rank_liquidity_long_only" for s in strategies):
        strategies.append({"name": "wrds_rank_liquidity_long_only", "signal": "liquidity_z", "method": "rank_long_only"})
    return cfg


def main() -> None:
    parser = argparse.ArgumentParser(description="Create WRDS experiment YAML templates.")
    parser.add_argument("--base-signals", default="configs/wrds_signals.yaml")
    parser.add_argument("--base-portfolio", default="configs/wrds_portfolio_risk.yaml")
    parser.add_argument("--output-dir", default="configs/experiments")
    args = parser.parse_args()

    base_signals = read_yaml(Path(args.base_signals))
    base_portfolio = read_yaml(Path(args.base_portfolio))
    out = Path(args.output_dir)

    templates = {
        "wrds_signals_no_quality.yaml": make_no_quality_signal(base_signals),
        "wrds_signals_lowvol_value.yaml": make_lowvol_value_signal(base_signals),
        "wrds_portfolio_risk_no_quality.yaml": make_no_quality_portfolio(base_portfolio),
        "wrds_portfolio_risk_lowvol_value.yaml": make_lowvol_value_portfolio(base_portfolio),
        "wrds_portfolio_risk_top10.yaml": make_top10_portfolio(base_portfolio),
        "wrds_portfolio_risk_cost_2x.yaml": make_cost2x_portfolio(base_portfolio),
        "wrds_portfolio_risk_liquidity_only.yaml": make_liquidity_only_portfolio(base_portfolio),
    }
    for name, cfg in templates.items():
        path = out / name
        write_yaml(path, cfg)
        print(f"wrote {path}")

    commands = out / "experiment_commands.md"
    commands_text = """# WRDS Experiment Commands

These commands assume the base production DB exists at `data/processed/research.duckdb`.
For signal experiments, copy the DB first so the base run is not overwritten.

## No-quality composite

```bash
mkdir -p data/processed/experiments/no_quality
cp data/processed/research.duckdb data/processed/experiments/no_quality/research.duckdb
python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/experiments/no_quality/research.duckdb \
  --config configs/experiments/wrds_signals_no_quality.yaml \
  --output-dir data/processed/experiments/no_quality/signals
python -m src.backtest.run_wrds_portfolio_risk \
  --config configs/experiments/wrds_portfolio_risk_no_quality.yaml
python -m src.reporting.run_wrds_visual_report \
  --portfolio-dir data/processed/experiments/no_quality/portfolio_risk \
  --signal-dir data/processed/experiments/no_quality/signals
```

## Low-vol/value composite

```bash
mkdir -p data/processed/experiments/lowvol_value
cp data/processed/research.duckdb data/processed/experiments/lowvol_value/research.duckdb
python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/experiments/lowvol_value/research.duckdb \
  --config configs/experiments/wrds_signals_lowvol_value.yaml \
  --output-dir data/processed/experiments/lowvol_value/signals
python -m src.backtest.run_wrds_portfolio_risk \
  --config configs/experiments/wrds_portfolio_risk_lowvol_value.yaml
python -m src.reporting.run_wrds_visual_report \
  --portfolio-dir data/processed/experiments/lowvol_value/portfolio_risk \
  --signal-dir data/processed/experiments/lowvol_value/signals
```

## Top 10%, cost 2x, and liquidity-only portfolio-only diagnostics

```bash
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_top10.yaml
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_cost_2x.yaml
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_liquidity_only.yaml
```
"""
    commands.write_text(commands_text, encoding="utf-8")
    print(f"wrote {commands}")


if __name__ == "__main__":
    main()
