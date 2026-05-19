# v1.1.0 WRDS nameenddt hotfix runbook

## What this fixes

The WRDS 25-PERMNO smoke test reached the SQL execution stage and failed because `crsp.stocknames` uses `NAMEENDDT`, not `NAMEENDT`, as the name-history end-date column.

## Run order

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

## Safe summary command

Do not query `pit_audit_log.detail`; the v1.0.0 schema does not have that column. Use:

```sql
SELECT source_table, feature_name, passed, COUNT(*) AS n
FROM pit_audit_log
WHERE source_table = 'fundamentals_pti'
   OR feature_name = 'fundamentals_pti'
GROUP BY source_table, feature_name, passed;
```

Do not print licensed WRDS rows or share `.pgpass`, `.env`, or password output.
