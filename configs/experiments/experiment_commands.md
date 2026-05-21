# WRDS Experiment Commands

These commands assume the base production DB exists at `data/processed/research.duckdb`.
For signal experiments, copy the DB first so the base run is not overwritten.

## No-quality composite

```bash
mkdir -p data/processed/experiments/no_quality
cp data/processed/research.duckdb data/processed/experiments/no_quality/research.duckdb
python -m src.signals.run_wrds_value_quality_signals   --db data/processed/experiments/no_quality/research.duckdb   --config configs/experiments/wrds_signals_no_quality.yaml   --output-dir data/processed/experiments/no_quality/signals
python -m src.backtest.run_wrds_portfolio_risk   --config configs/experiments/wrds_portfolio_risk_no_quality.yaml
python -m src.reporting.run_wrds_visual_report   --portfolio-dir data/processed/experiments/no_quality/portfolio_risk   --signal-dir data/processed/experiments/no_quality/signals
```

## Low-vol/value composite

```bash
mkdir -p data/processed/experiments/lowvol_value
cp data/processed/research.duckdb data/processed/experiments/lowvol_value/research.duckdb
python -m src.signals.run_wrds_value_quality_signals   --db data/processed/experiments/lowvol_value/research.duckdb   --config configs/experiments/wrds_signals_lowvol_value.yaml   --output-dir data/processed/experiments/lowvol_value/signals
python -m src.backtest.run_wrds_portfolio_risk   --config configs/experiments/wrds_portfolio_risk_lowvol_value.yaml
python -m src.reporting.run_wrds_visual_report   --portfolio-dir data/processed/experiments/lowvol_value/portfolio_risk   --signal-dir data/processed/experiments/lowvol_value/signals
```

## Top 10%, cost 2x, and liquidity-only portfolio-only diagnostics

```bash
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_top10.yaml
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_cost_2x.yaml
python -m src.backtest.run_wrds_portfolio_risk --config configs/experiments/wrds_portfolio_risk_liquidity_only.yaml
```
