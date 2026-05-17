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
