# Recruiter One-Pager

## Project

**Risk-Aware Equity Factor Portfolio Engine: From Alpha Signals to Cost-Aware Portfolio Risk Validation**

## One-line pitch

I did not just backtest factors; I built a reproducible research and risk engine that tests whether factor ideas survive PIT controls, costs, capacity, optimization constraints, risk attribution, regime overlays, and validation diagnostics.

## Why it matters

Most student factor projects stop at gross Sharpe. This project turns the workflow into a small institutional-style stack: data integrity, signal diagnostics, portfolio feasibility, execution costs, risk attribution, validation, and model-risk documentation.

## Main deliverables

- Python/DuckDB research pipeline.
- Config-driven experiments.
- Streamlit dashboard.
- Final report and model validation memo.
- Unit tests and CI workflow.
- Explicit failure-case reporting.

## Best interview angles

- How point-in-time leakage was controlled.
- Why value/quality were deferred instead of faked.
- Why PBO failure downgrades the conclusion.
- Why the regime overlay is risk control, not alpha timing.
- How cost and capacity diagnostics change the interpretation of gross returns.
