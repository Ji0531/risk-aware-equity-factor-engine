# Risk-Aware Equity Factor Portfolio Engine

**From alpha signals to cost-aware portfolio risk validation**

This repository is a portfolio-grade research platform for evaluating whether common equity factor ideas remain credible after point-in-time data controls, transaction costs, capacity constraints, risk attribution, stress testing, regime overlays, and robustness validation.

> **Positioning:** I did not just backtest factors; I built a credible research and risk engine.

This project is not a market-beating claim, not investment advice, and not a live-trading system. It is a reproducible research and model-risk framework designed for Quant Research, Systematic Equity, Portfolio Analyst, Market Risk, and Quant Developer recruiting.

---

## What this project demonstrates

The project starts with a public-data MVP and then extends to an institutional WRDS route:

| Release | Scope | Result |
|---|---|---|
| v1.0.0 | Public MVP, costs, risk, validation, dashboard, report | `research_supported_with_limitations` |
| v1.1.0 | CRSP/Compustat/CCM ingestion, PIT fundamentals, value/quality activation | `institutional_extension_supported_with_limitations` |
| v1.2.0 | WRDS portfolio/risk extension and public-vs-WRDS portfolio comparison | `wrds_portfolio_risk_supported_with_limitations` |
| v1.3.0 | WRDS validation/dashboard integration | `wrds_validation_dashboard_supported_with_limitations` |
| v1.4.0 | Final recruiter package, evidence index, resume bullets, interview script | `portfolio_grade_research_platform_supported_with_limitations` |

The final WRDS route uses aggregate diagnostics only. **Licensed WRDS raw rows are not included in this repository or release assets.**

---

## Headline evidence

### Public MVP

- Built a public-data factor research pipeline with point-in-time checks, monthly signal diagnostics, cost tiers, optimizer diagnostics, VaR/ES, factor attribution, stress testing, regime overlay, and validation.
- Final public validation conclusion: `research_supported_with_limitations`.
- PBO-style proxy warning remained visible: the project explicitly documents overfitting risk rather than hiding it.

### WRDS institutional extension

- Expanded from a 50-name public MVP universe to a CRSP/Compustat/CCM institutional route.
- Built a WRDS signal panel with **688,455** signal rows and **7,786** CRSP securities.
- Activated filing-date-safe value and quality signals with mean coverage of roughly **88.7%** and **93.7%**.
- Extended the WRDS signal route into portfolio/risk diagnostics with **30** cost-tier metric rows and full aggregate risk reporting.
- Published final recruiter release with acceptance gate passed and no raw WRDS data redistributed.

---

## Core research questions

The report pre-registers and answers five questions:

1. **Signal validity:** Do value, momentum, quality, low-volatility, and liquidity signals show IC or spread evidence after preprocessing?
2. **Implementation validity:** Do portfolios retain meaningful behavior after transaction costs, turnover limits, and capacity constraints?
3. **Risk validity:** Does risk-aware construction reduce drawdown, tail risk, concentration, or unintended exposure versus naive baselines?
4. **Regime overlay validity:** Does conservative exposure scaling improve downside risk without aggressive factor timing?
5. **Robustness:** Are conclusions stable across validation splits, subperiods, cost assumptions, and portfolio variants?

---

## Repository map

```text
configs/      YAML configuration for data, signals, execution, risk, validation, WRDS routes, and releases
src/data/     data ingestion, DuckDB schema, WRDS connection, PIT audit, CRSP/Compustat/CCM pipeline
src/signals/  momentum, low-vol, liquidity, value, quality, preprocessing, composite scores, diagnostics
src/backtest/ baseline/optimized/WRDS portfolio engines, validation, metrics
src/risk/     VaR/ES, drawdown, attribution, stress testing, risk contribution
src/regime/   conservative regime state and exposure overlay
src/reporting/report and release artifact generators
dashboard/    Streamlit dashboard pages including WRDS Institutional and Final Recruiter Package
docs/         final reports, model validation memos, release notes, evidence index, resume/interview artifacts
tests/        acceptance, regression, leakage, cost, risk, optimizer, and packaging tests
```

---

## Reproducibility

The public MVP can be reproduced without WRDS using the public-data route. The institutional extension requires a valid WRDS account with CRSP, Compustat North America, and CCM access.

```bash
conda create -n risk-factor python=3.12 -y
conda activate risk-factor
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -q
```

Public report generation:

```bash
python -m src.reporting.run_packaging --project-root . --output-dir docs --include-pdf
```

WRDS institutional report generation requires local licensed data access and must not print or commit raw WRDS rows. Aggregate-only reports are generated with:

```bash
python -m src.reporting.run_final_recruiter_packaging \
  --config configs/final_recruiter_packaging.yaml
```

Dashboard:

```bash
streamlit run dashboard/app.py
```

---

## Final recruiting narrative

**One sentence:** I built a Python/DuckDB/Streamlit research platform that takes equity factor ideas through point-in-time data controls, transaction costs, capacity, constrained portfolio construction, VaR/ES, stress testing, regime overlays, and robustness validation, then extended it to WRDS with CRSP/Compustat/CCM while preserving model-risk limitations.

**What I would emphasize in interviews:** The strongest part of the project is not the Sharpe ratio. It is the discipline: every stage has acceptance gates, negative results are documented, raw licensed data is not redistributed, and the final conclusion is deliberately limited.

---

## Important limitations

- This repository does not contain raw WRDS data.
- Results are research diagnostics, not investment advice.
- The public MVP has survivorship and public-data limitations.
- The WRDS route improves data lineage and universe breadth but does not prove deployable alpha.
- PBO/overfitting warnings are intentionally retained.
