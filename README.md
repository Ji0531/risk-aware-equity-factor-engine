# Risk-Aware Equity Factor Portfolio Engine

**From Alpha Signals to Cost-Aware Portfolio Risk Validation**

> “I did not just backtest factors; I built a credible research and risk engine.”

This repository is a recruiting-grade quantitative finance project for Quant Research, Systematic Equity, Portfolio Analyst, Market Risk, and Quant Developer roles. The project is not marketed as a market-beating strategy. It is a research platform for testing whether equity factor ideas remain credible after point-in-time data controls, transaction costs, capacity, risk attribution, VaR/ES, stress testing, walk-forward validation, and model-risk discipline.

## Executive charter

### Project thesis

Known equity factors such as value, momentum, quality, and low volatility are not the differentiated part of this project. The differentiated part is a reproducible engine that tests whether those ideas survive implementation frictions:

- point-in-time data availability and leakage checks;
- public-only versus institutional data limitations;
- transaction costs, spread proxy, square-root impact, and ADV participation limits;
- portfolio constraints, covariance instability, and fallback logic;
- drawdown, factor attribution, VaR/Expected Shortfall, and stress scenarios;
- walk-forward validation, robustness, negative results, and model-risk documentation.

### Default MVP route

The MVP uses the public-only route:

- **Prices:** `yfinance` fallback unless Tiingo or Alpha Vantage keys are available.
- **Benchmark factors:** Kenneth French Data Library.
- **Fundamentals:** deferred until SEC EDGAR/companyfacts pipeline is ready.
- **Signals in MVP:** momentum 12-1, low volatility, liquidity screen/penalty. Value and quality are explicitly marked deferred if PIT fundamentals are unavailable.
- **Database:** DuckDB for local reproducibility.
- **Universe:** 50–150 liquid U.S. large-cap names, with explicit survivorship-bias disclosure.

### Pre-registered research questions

1. **Signal validity:** Do value, momentum, quality, and low-volatility signals show positive information coefficient or spread returns after winsorization, z-scoring, and sector neutralization?
2. **Implementation validity:** Do factor portfolios retain economically meaningful performance after transaction costs, turnover limits, and capacity constraints?
3. **Risk validity:** Does risk-aware construction reduce drawdown, tail loss, unintended sector/factor concentration, and VaR/ES exposure versus naive rank-weighting?
4. **Regime overlay validity:** Does conservative exposure scaling improve downside risk net of costs without relying on unstable factor timing?
5. **Robustness:** Are results directionally stable across subperiods, rebalance frequencies, transaction cost assumptions, universe choices, covariance estimators, and portfolio constraints?

No final performance claim is allowed until these questions are documented and tested.

## Build order

1. PIT data pipeline and audit tests.
2. Benchmark factor replication and signal diagnostics.
3. Baseline rank portfolio and gross backtest.
4. Costs and capacity before advanced optimization.
5. Constrained optimizer and risk attribution.
6. Walk-forward validation and failure cases.
7. Conservative regime overlay last.

## Week 1 acceptance gate

Week 1 is a scope, reproducibility, and architecture gate. No modeling yet.

- [ ] Repository skeleton exists.
- [ ] Config files exist and lock default assumptions.
- [ ] SQL schema exists and initializes a DuckDB database.
- [ ] Research questions are written before results.
- [ ] Public-only limitations are documented.
- [ ] Data acceptance gate is defined for Week 2.
- [ ] `pytest` smoke tests pass.

## Quick start

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
pytest -q
```

Expected Week 1 output:

```text
Initialized DuckDB database at data/processed/research.duckdb
... tests passed ...
```

## Repository map

```text
configs/        YAML experiment assumptions and gates
sql/            DuckDB schema and future WRDS/SEC SQL views
src/            Modular research engine source code
notebooks/      Presentation notebooks; not the production engine
dashboard/      Streamlit dashboard scaffold
tests/          Leakage, schema, cost, risk, and validation tests
docs/           Final report and model validation memo drafts
```

## Key controls

- All features must have a source timestamp no later than the rebalance date.
- Every performance table must eventually report gross, linear-net, spread-net, impact-net, and capacity-adjusted results.
- Regime logic is a risk overlay only: exposure scaling, turnover gating, threshold widening, and momentum crash control.
- Negative results are recruiting artifacts, not failures to hide.
- If public-only current constituents are used, results are labeled research-platform validation, not institutional survivorship-free performance.

## Current status

**Phase:** Week 1 — research charter and repository setup.  
**Modeling status:** blocked until Week 2 data audit gate passes.  
**Next milestone:** ingest prices, create security master, initialize DuckDB, and run PIT audit samples.
