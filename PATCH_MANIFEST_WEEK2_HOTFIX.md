# Week 2 Hotfix Manifest

This patch fixes two issues surfaced by the first full-universe run.

## Fixed

1. Tiingo `429 Too Many Requests` resilience
   - Adds retry/backoff handling.
   - Respects `Retry-After` when present.
   - Adds cache-aware reruns from `data/raw/prices/<vendor>/<ticker>.json`.
   - Adds `--max-retries`, `--backoff-seconds`, `--no-cache`, and `--continue-on-error`.

2. API key hygiene
   - Tiingo token is now sent through the `Authorization` header, not URL parameters.
   - Error messages redact key/token-like parameters.

3. WRDS access verification
   - Adds optional `requirements-wrds.txt`.
   - Adds `src/data/wrds_access_probe.py`.
   - Adds `docs/wrds_access_probe_runbook.md`.
   - Adds `scripts/wrds_access_probe.sh`.

## Modified files

- `src/data/ingest_prices.py`
- `src/data/run_data_pipeline.py`

## Added files

- `requirements-wrds.txt`
- `src/data/wrds_access_probe.py`
- `docs/wrds_access_probe_runbook.md`
- `scripts/wrds_access_probe.sh`
- `tests/test_ingest_prices_rate_limit_and_cache.py`
- `tests/test_wrds_access_probe.py`
- `PATCH_MANIFEST_WEEK2_HOTFIX.md`
