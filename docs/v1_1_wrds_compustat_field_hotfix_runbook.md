# v1.1.0 WRDS Compustat field-availability hotfix runbook

## Problem

The 25-PERMNO smoke test reached actual WRDS SQL execution but failed at `comp.fundq`:

```text
column "gpq" does not exist
LINE 10: gpq AS gross_profit
```

This means WRDS credentials, CRSP, CCM, and the previous `nameenddt` fix are no longer the blocker. The blocker is a Compustat quarterly field-availability mismatch.

## Fix

The pipeline now inspects `information_schema.columns` for `comp.funda` and `comp.fundq` before building SQL. Optional fields are selected as NULL when unavailable. Quarterly gross profit uses:

```text
1. gpq, if available
2. saleq - cogsq, if both are available
3. NULL, otherwise
```

Annual gross profit uses the equivalent `gp` or `sale - cogs` fallback.

## Commands

```bash
pytest -q

export WRDS_USERNAME=paul03210

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --connection-test

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --dry-run \
  --limit-permnos 25

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --limit-permnos 25
```

## Notes

Dry-run SQL is a template. Actual SQL execution uses live WRDS metadata introspection, so it may replace unavailable fields with NULLs or derived expressions.

Do not send licensed WRDS rows. Send only row counts and PIT audit summaries.
