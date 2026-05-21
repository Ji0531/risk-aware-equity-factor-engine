# Risk-Aware Equity Factor Engine

A Python research engine for testing US equity factor ideas from signal construction through portfolio risk diagnostics.

The project has two data routes:

- a public-data MVP for quick iteration;
- a WRDS route using CRSP, Compustat, and CCM for point-in-time fundamentals, delisting-aware returns, and larger-universe experiments.

The Streamlit app includes a small aggregate demo, so the dashboard opens even when the private `data/` folder is not present.

## What it does

- Builds factor signals: momentum, low-volatility, liquidity, value, and quality/profitability.
- Forms long-only rank portfolios and evaluates gross, net, spread, impact, and capacity-adjusted cost tiers.
- Reports Sharpe, annualized return, drawdown, ending wealth, turnover, VaR, and expected shortfall.
- Compares 21 WRDS experiment variants, including quality fixes, low-vol/value composites, cost stress, and subperiod tests.
- Summarizes the final results in a clean Streamlit dashboard.

## Main results

| Question | Result |
|---|---|
| Best full-period single factor by Sharpe | **Low-volatility** |
| Best full-period composite by Sharpe | **lowvol_value** |
| Best full-period composite by return | **profitability_only** |
| Best quality replacement | **profitability_only** |
| Best composite in 2010–2014 and 2015–2019 | **lowvol_value** |
| Best composite in 2020–2024 | **profitability_only** |

The original quality definition was weak. A component audit showed that the leverage penalty worked against the signal; replacing the quality sleeve with gross profitability improved the quality strategy across the tested subperiods.

## Quick start

```bash
conda create -n risk-factor python=3.12 -y
conda activate risk-factor
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run dashboard/app.py
```

The app will use `demo_outputs/` by default. If your local `data/processed/` folder exists, the dashboard automatically reads the latest generated outputs instead.

## WRDS run

WRDS data is not included in this repository. With a WRDS account:

```bash
pip install -r requirements-wrds.txt
export WRDS_USERNAME="your_wrds_username"

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --create-pgpass

python -m src.data.wrds_access_probe \
  --username "$WRDS_USERNAME"

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME"

python -m src.signals.run_wrds_value_quality_signals \
  --db data/processed/research.duckdb \
  --config configs/wrds_signals.yaml \
  --output-dir data/processed/signals_wrds_full

python -m src.backtest.run_wrds_portfolio_risk \
  --config configs/wrds_portfolio_risk.yaml

python -m src.reporting.run_wrds_visual_report \
  --config configs/wrds_visual_report.yaml
```

For experiment comparison:

```bash
python -m src.reporting.run_experiment_registry \
  --config configs/experiment_registry.yaml

python scripts/build_final_experiment_synthesis.py
```

## Repository map

```text
configs/       YAML configs for data, signals, portfolios, risk, WRDS, and experiments
src/           data, signal, portfolio, risk, execution, and reporting code
dashboard/     Streamlit app
demo_outputs/  aggregate demo outputs used when data/ is not present
docs/          methodology notes and final experiment synthesis
tests/         unit and acceptance tests
scripts/       experiment and reporting helpers
```

## Data note

Do not commit WRDS raw data, DuckDB databases, `.env`, `.pgpass`, or security-level licensed files. Keep those files local and use aggregate CSVs, plots, and markdown reports for demos.
