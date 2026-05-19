# PATCH_MANIFEST_V1_1_0_WRDS.md

## v1.1.0 WRDS institutional extension

This patch starts the institutional route after the v1.0.0 public-MVP release.
It adds WRDS/CRSP/Compustat/CCM extraction scaffolding, PIT fundamentals loading,
CRSP delisting-return adjustment, fundamental value/quality signal utilities,
WRDS-safe runbooks, and tests that do not require licensed data.

## Files added or modified

- `configs/wrds.yaml`
- `src/data/wrds_connection.py`
- `src/data/wrds_institutional.py`
- `src/data/run_wrds_institutional_pipeline.py`
- `src/signals/fundamental_signals.py`
- `sql/wrds_extract_prices.sql`
- `sql/wrds_extract_fundamentals.sql`
- `docs/v1_1_wrds_institutional_runbook.md`
- `docs/release_notes_v1_1_0_draft.md`
- `scripts/wrds_institutional_smoke_test.sh`
- `tests/test_v1_1_wrds_institutional.py`

## Safety rules

- Do not commit WRDS licensed data.
- Do not print licensed data rows in terminal summaries.
- Do not send WRDS password, `.pgpass`, or raw extracted data to ChatGPT.
- Use `--dry-run` first to inspect SQL without querying rows.
- Use `--limit-permnos` smoke tests before full WRDS extracts.

## Acceptance gate

- `pytest -q` passes.
- `python -m src.data.run_wrds_institutional_pipeline --dry-run ...` prints SQL and writes no licensed rows.
- Small `--limit-permnos` run populates `security_master`, `prices_daily`, and `fundamentals_pti`.
- PIT audit confirms all feature source timestamps are `<= rebalance_date`.
- Public v1.0.0 conclusions are not overwritten until WRDS route is validated.
