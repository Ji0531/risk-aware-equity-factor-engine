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
