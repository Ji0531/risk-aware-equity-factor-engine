# PATCH_MANIFEST_V1_1_0_WRDS_CONNECTION_HOTFIX

## Purpose

Fix the v1.1.0 WRDS smoke-test failure caused by unsafe interactive WRDS login prompts and mistyped usernames.

## Files

- `src/data/wrds_connection.py`
- `src/data/run_wrds_institutional_pipeline.py`
- `tests/test_v1_1_wrds_connection_hardening.py`
- `scripts/wrds_connection_preflight.sh`
- `docs/v1_1_wrds_connection_hotfix_runbook.md`

## Behavior

- Rejects non-ASCII WRDS usernames such as accidental IME-prefixed input.
- Checks `~/.pgpass` before querying WRDS.
- Runs a tiny `SELECT 1` preflight with `psycopg2` and no licensed rows.
- Adds `--connection-test` and `--allow-prompt` CLI flags.
- Keeps default WRDS pipeline non-interactive to avoid accidental credential mistakes.
