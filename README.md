# Risk-Aware Equity Factor Portfolio Engine

**From Alpha Signals to Cost-Aware Portfolio Risk Validation**

> I did not just backtest factors; I built a credible research and risk engine.

This repository implements an end-to-end systematic equity research platform that tests whether factor ideas survive point-in-time controls, transaction costs, capacity, risk attribution, VaR/ES, stress testing, regime overlays, and validation diagnostics.

The project is designed for quant research, systematic equity, portfolio analyst, market risk, and quant developer recruiting. It is not a live trading system and does not claim market-beating performance.

## What this project demonstrates

- Point-in-time data discipline and explicit leakage tests.
- Public MVP data route with disclosed survivorship limitations.
- WRDS/CRSP/Compustat/CCM route prepared and entitlement-probed.
- Momentum, low-volatility, liquidity, and composite signal diagnostics.
- Baseline portfolios, constrained MVO portfolios, and fallback logic.
- Gross, linear-net, spread-net, impact-net, and capacity-adjusted results.
- Transaction-cost and capacity analytics with ADV participation diagnostics.
- VaR/ES, drawdown, factor attribution, sector exposure, risk contribution, and stress tests.
- Conservative regime overlay for exposure scaling and downside control, not alpha timing.
- Validation appendix with subperiods, cost sensitivity, purged CV, bootstrap uncertainty, PBO-style overfitting warning, and failure cases.
- Streamlit dashboard, model validation memo, final report, resume bullets, and interview pitch.

## Current conclusion

The validation gate supports the conclusion:

```text
research_supported_with_limitations
```

The important limitation is that the PBO-style proxy failed, so strategy selection should not be framed as a finalized deployable strategy. The platform is credible as a research/risk engine and as a foundation for the WRDS-enhanced institutional replication route.

## Reproduce the project locally

```bash
conda create -n risk-factor python=3.12 -y
conda activate risk-factor
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Then run the pipeline in order:

```bash
python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
python -m src.data.universe_builder --db data/processed/research.duckdb --schema sql/schema.sql
python -m src.data.run_data_pipeline --vendor tiingo --start 2010-01-01 --sleep-seconds 3 --max-retries 6 --backoff-seconds 60
python -m src.signals.run_signal_pipeline --db data/processed/research.duckdb --config configs/signals.yaml --output-dir data/processed/signals
python -m src.backtest.run_baseline_backtest --db data/processed/research.duckdb --backtest-config configs/backtest.yaml --optimizer-config configs/optimizer.yaml --output-dir data/processed/backtests
python -m src.execution.run_cost_capacity --db data/processed/research.duckdb --backtest-dir data/processed/backtests --execution-config configs/execution.yaml --output-dir data/processed/costs_capacity
python -m src.backtest.run_optimized_backtest --db data/processed/research.duckdb --optimizer-config configs/optimizer.yaml --output-dir data/processed/optimized
python -m src.risk.run_risk_report --db data/processed/research.duckdb --risk-config configs/risk.yaml --backtest-dir data/processed/backtests --cost-dir data/processed/costs_capacity --optimized-dir data/processed/optimized --output-dir data/processed/risk
python -m src.regime.run_regime_overlay --db data/processed/research.duckdb --regime-config configs/regime.yaml --cost-dir data/processed/costs_capacity --optimized-dir data/processed/optimized --output-dir data/processed/regime
python -m src.backtest.run_validation_report --db data/processed/research.duckdb --validation-config configs/validation.yaml --cost-dir data/processed/costs_capacity --optimized-dir data/processed/optimized --risk-dir data/processed/risk --regime-dir data/processed/regime --signal-dir data/processed/signals --output-dir data/processed/validation
python -m src.reporting.run_packaging --project-root . --output-dir docs --include-pdf
```

Run tests:

```bash
pytest -q
```

Launch the dashboard:

```bash
streamlit run dashboard/app.py
```

## Main artifacts

```text
docs/final_report.md
docs/final_report.html
docs/final_report.pdf
docs/model_validation_memo.md
docs/recruiter_readme.md
docs/resume_bullets.md
docs/interview_pitch.md
docs/reproducibility_checklist.md
data/processed/validation/validation_acceptance_summary.csv
```

## Important limitations

- The current MVP uses a public, current-large-cap universe and therefore has survivorship and universe-selection limitations.
- Value and quality signals remain deferred until PIT fundamentals are connected through WRDS/Compustat/CCM or filing-date anchored public data.
- Transaction costs use proxies rather than actual execution records.
- Capacity estimates depend on simplified ADV and impact assumptions.
- Regime overlay is an exposure/risk-control module, not a next-regime alpha prediction model.
- PBO-style validation warns that in-sample winners may not be reliable out of sample.

## Interview framing

The right pitch is not “I found a market-beating strategy.”

The right pitch is:

> I built a small institutional-style research stack that shows how a factor idea moves through PIT data controls, signal diagnostics, portfolio construction, costs, capacity, risk attribution, stress testing, conservative regime overlays, and validation. The conclusion is intentionally limited: the platform works, the results are not a live-trading claim, and the next institutional extension is WRDS/CRSP/Compustat replication.
