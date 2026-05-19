# v1.1.0 WRDS nameenddt / PIT audit schema hotfix

Fixes the first real WRDS smoke-test SQL failure after credential preflight succeeded.

## Changes

- `src/data/wrds_institutional.py`
  - Use `names.nameenddt`, not `names.nameendt`, in CRSP stocknames date-range join.
  - Use `CAST(NULL AS DATE) AS rdq` for Compustat annual SQL so annual fundamentals do not assume a quarterly report-date column.
  - Add `insert_wrds_pit_audit_log()` to write WRDS PIT audit rows into the existing v1.0.0 `pit_audit_log` schema safely.
- `src/data/run_wrds_institutional_pipeline.py`
  - Use schema-safe WRDS PIT audit insertion and report `rows_logged`.
- `sql/wrds_extract_prices.sql`
  - Replace `nameendt` with `nameenddt`.
- `tests/test_v1_1_wrds_institutional.py`
  - Regression tests for CRSP stocknames `nameenddt`, annual `rdq` fallback, and schema-safe PIT audit insertion.

## Reason

The WRDS smoke test failed with:

```text
psycopg2.errors.UndefinedColumn: column names.nameendt does not exist
HINT: Perhaps you meant to reference the column "names.nameenddt".
```

The local `pit_audit_log` table also uses `source_table` / `feature_name` / `filing_date` rather than a `detail` column, so the audit insert path needed to be schema-safe.
