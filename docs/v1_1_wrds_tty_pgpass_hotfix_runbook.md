# v1.1.0 WRDS TTY / `.pgpass` Hotfix Runbook

## Why this hotfix exists

Do not create WRDS `.pgpass` from a Python here-document such as:

```bash
python - <<'PY'
import wrds
wrds.Connection(wrds_username="paul03210")
PY
```

A here-document feeds Python's standard input with script text. If the WRDS
package calls `input()` for username/password setup, there may be no interactive
stdin left, which raises `EOFError: EOF when reading a line`.

## Correct setup

```bash
export WRDS_USERNAME=paul03210
bash scripts/wrds_create_pgpass.sh
```

The script uses `getpass` through the pipeline CLI. The password is not echoed,
not printed, and not returned.

Then run:

```bash
python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --connection-test
```

Only after connection-test passes should you run the 25-PERMNO smoke test.

## Do not share

- WRDS password
- `.pgpass`
- licensed CRSP/Compustat rows
