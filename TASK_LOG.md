# Task Log

## Week 1 — Research charter and repo setup

| ID | Priority | Task | Artifact | Owner | Status | Acceptance gate |
|---|---:|---|---|---|---|---|
| W1-P0-001 | P0 | Freeze research questions | README.md, docs/final_report.md | You | Open | Research questions appear before any result |
| W1-P0-002 | P0 | Create repository skeleton | repo tree | You | Open | Folders and placeholder modules exist |
| W1-P0-003 | P0 | Create config files | configs/*.yaml | You | Open | Defaults are explicit and conservative |
| W1-P0-004 | P0 | Create SQL schema | sql/schema.sql | You | Open | DuckDB initializes without error |
| W1-P0-005 | P0 | Define data audit gate | tests/test_pit_alignment.py | You | Open | Future timestamps raise AssertionError |
| W1-P1-001 | P1 | Create model-risk memo draft | docs/model_validation_memo.md | You | Open | Memo has all required headings |
| W1-P1-002 | P1 | Add smoke tests | tests/*.py | You | Open | pytest passes |

## Week 2 preview

| ID | Priority | Task | Artifact | Acceptance gate |
|---|---:|---|---|---|
| W2-P0-001 | P0 | Ingest prices and volume | data/raw, prices_daily | Price rows load into DuckDB |
| W2-P0-002 | P0 | Build security master | security_master | Each ticker maps to security_id |
| W2-P0-003 | P0 | Run PIT audit sample | notebooks/01_data_audit.ipynb | All source timestamps <= rebalance date |

## Week 2 kickoff update

- Primary public data vendor set to Tiingo because the user has a Tiingo API key.
- Alpha Vantage retained as fallback.
- FRED key available for macro/regime diagnostics.
- WRDS/CRSP/Compustat route remains institutional extension pending university access.
- Mac setup should use an isolated conda environment, not base.

## Week 3 kickoff update

| ID | Priority | Task | Artifact | Owner | Status | Acceptance gate |
|---|---:|---|---|---|---|---|
| W3-P0-001 | P0 | Build monthly price/volume signals | `src/signals/pipeline.py` | You | Ready | `factor_signals_monthly` populated |
| W3-P0-002 | P0 | Run preprocessing controls | `src/signals/preprocess.py` | You | Ready | winsorize, z-score, sector-aware output exists |
| W3-P0-003 | P0 | Create composite score | `src/signals/composite.py` | You | Ready | no optimized weights; min component gate enforced |
| W3-P0-004 | P0 | Run signal diagnostics | `data/processed/signals/*.csv` | You | Ready | IC, rank IC, spreads, missingness, correlations, turnover saved |
| W3-P1-001 | P1 | Prepare notebook inspection path | `notebooks/03_signal_diagnostics.ipynb` | You | Ready | notebook reads diagnostic CSVs |

## WRDS access update

- WRDS access probe passed for CRSP, Compustat, CCM, and WRDS Cloud/SSH.
- MVP signal engine still uses public price/volume data to preserve the MVP-first build order.
- Institutional extension can now add CRSP survivorship-aware prices and Compustat/CCM filing-date fundamentals after the baseline signal/backtest workflow is stable.

## Week 4 kickoff update

| ID | Priority | Task | Artifact | Owner | Status | Acceptance gate |
|---|---:|---|---|---|---|---|
| W4-P0-001 | P0 | Build equal-weight benchmark | `src/portfolio/baseline.py` | You | Ready | weights sum to 1 by rebalance date |
| W4-P0-002 | P0 | Build rank-weight long-only portfolios | `src/portfolio/baseline.py` | You | Ready | cap and fully-invested checks pass |
| W4-P0-003 | P0 | Mark portfolios to market daily | `src/backtest/engine.py` | You | Ready | daily gross PnL exists |
| W4-P0-004 | P0 | Persist weights/trades/risk snapshots | DuckDB tables | You | Ready | `portfolio_weights`, `executions`, `risk_snapshot` populated |
| W4-P1-001 | P1 | Create baseline metrics and wealth CSVs | `data/processed/backtests/*.csv` | You | Ready | gross and linear-net metrics saved |
| W4-P1-002 | P1 | Add Week 4 tests | `tests/test_week4_*.py` | You | Ready | `pytest -q` passes |

## Week 5 kickoff update

| ID | Priority | Task | Artifact | Owner | Status | Acceptance gate |
|---|---:|---|---|---|---|---|
| W5-P0-001 | P0 | Recompute trade costs from Week 4 executions | `src/execution/cost_capacity_pipeline.py` | You | Ready | linear, spread, impact costs populated |
| W5-P0-002 | P0 | Create spread-net and impact-net returns | `data/processed/costs/cost_adjusted_metrics.csv` | You | Ready | gross, linear-net, spread-net, impact-net, capacity-adjusted tiers exist |
| W5-P0-003 | P0 | Compute ADV participation diagnostics | `data/processed/costs/adv_participation.csv` | You | Ready | no undocumented participation breach |
| W5-P0-004 | P0 | Build AUM capacity curve | `data/processed/costs/capacity_curve.csv` | You | Ready | capacity and break-even/practical AUM summary saved |
| W5-P1-001 | P1 | Add Week 5 tests | `tests/test_week5_cost_capacity_pipeline.py` | You | Ready | `pytest -q` passes |
| W5-P1-002 | P1 | Prepare notebook inspection path | `notebooks/05_transaction_costs_capacity.ipynb` | You | Ready | notebook reads cost CSVs |

## Week 6 kickoff update

| ID | Priority | Task | Artifact | Owner | Status | Acceptance gate |
|---|---:|---|---|---|---|---|
| W6-P0-001 | P0 | Implement constrained MVO objective | `src/portfolio/optimizer_mvo.py` | You | Ready | CVXPY solve returns feasible long-only weights |
| W6-P0-002 | P0 | Add covariance shrinkage | `src/portfolio/optimizer_mvo.py` | You | Ready | Ledoit-Wolf or documented sample covariance fallback |
| W6-P0-003 | P0 | Add solver diagnostics and fallback | `optimizer_diagnostics.csv` | You | Ready | status, objective, constraints, fallback flag saved by rebalance |
| W6-P0-004 | P0 | Backtest optimized strategies | `src/backtest/optimized_engine.py` | You | Ready | optimized daily returns, weights, trades, risk snapshots exist |
| W6-P1-001 | P1 | Add optimizer acceptance summary | `optimizer_acceptance_summary.csv` | You | Ready | solver success rate >= 95% or documented fallback |
| W6-P1-002 | P1 | Add Week 6 tests | `tests/test_week6_optimizer.py` | You | Ready | `pytest -q` passes |
| W6-P1-003 | P1 | Prepare notebook inspection path | `notebooks/06_optimizer_diagnostics.ipynb` | You | Ready | notebook reads Week 6 optimizer CSVs |

## Week 7 — Risk, attribution, and stress testing

Status: patch ready.

Tasks completed:

- Added drawdown path and drawdown summary utilities.
- Added prior-window rolling historical VaR/ES and exception timeline utilities.
- Added full-sample and rolling FF5 + momentum factor attribution.
- Added sector exposure, concentration, security risk contribution, and sector risk contribution utilities.
- Added transparent stress-scenario loss estimates.
- Added Week 7 risk report CLI and risk acceptance summary.
- Added DuckDB persistence for `week7_%` risk snapshots.
- Added Week 7 tests.

Local reconstructed-repo validation: targeted Week 7 tests passed; full reconstructed test suite passed with 52 passing tests and 2 skips in the sandbox environment.


## Week 8 tasks

- Added rule-based regime features from market volatility, drawdown, optional VIX, credit spread, and term spread.
- Added state classification: normal, elevated, stress, panic.
- Added overlay policies: base, volatility-scaled, stress-scaled, stress-scaled-costed, momentum-crash-filter.
- Added lagged-policy application to prevent same-day look-ahead.
- Added ablation, acceptance summary, and risk_snapshot persistence.

## Week 8 — Regime overlay

- Added rule-based stress regime detection.
- Added lagged exposure scaling policy.
- Added conservative momentum-crash warning.
- Added base vs rule-overlay ablation metrics.
- Added regime acceptance summary and documented-failure path.

## Week 8 — Conservative regime overlay

- Added rule-based stress regime features.
- Added exposure scaling policy.
- Added turnover gating and rebalance threshold multipliers.
- Added momentum crash filter.
- Added base versus overlay ablation outputs.
- Added acceptance summary that documents both improvements and failed overlay experiments.


## Week 8 tasks

- Implemented rule-based regime state timeline.
- Implemented exposure scaling and momentum-crash filter.
- Implemented base vs regime-overlay ablation.
- Implemented acceptance summary and failure memo.
- Added Week 8 tests and runbook.

## Week 9 patch

- Added validation and robustness reporting layer.
- Added subperiod performance, transaction-cost sensitivity, purged CV diagnostics, block bootstrap intervals, PBO-style proxy, and failure-case memo.
- Validation conclusion is explicitly downgradeable to research observation if robustness gates fail.
