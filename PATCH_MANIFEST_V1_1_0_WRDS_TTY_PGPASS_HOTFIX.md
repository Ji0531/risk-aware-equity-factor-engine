# Patch Manifest — v1.1.0 WRDS TTY `.pgpass` Hotfix

Files changed:

- `src/data/wrds_connection.py`
- `src/data/run_wrds_institutional_pipeline.py`
- `tests/test_v1_1_wrds_connection_hardening.py`
- `scripts/wrds_create_pgpass.sh`
- `docs/v1_1_wrds_tty_pgpass_hotfix_runbook.md`

Purpose:

- Avoid WRDS interactive login inside Python here-documents.
- Add secure `--create-pgpass` CLI path using `getpass`.
- Escape `.pgpass` password fields correctly.
- Keep WRDS smoke tests non-interactive after `.pgpass` is created.
