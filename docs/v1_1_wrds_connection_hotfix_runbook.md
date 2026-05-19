# v1.1.0 WRDS connection hardening hotfix

This hotfix makes the WRDS institutional pipeline non-interactive by default.
It validates the username, checks `~/.pgpass`, runs a tiny `SELECT 1` preflight,
and only then allows the CRSP/Compustat/CCM queries to run.

## Why

The WRDS package may prompt:

```text
Enter your WRDS username [paul03210]:
```

If the default is correct, press Enter. Retyping the username with a non-English
IME active can introduce hidden non-ASCII characters, which can lead to connection
failures before any data is queried.

## Commands

```bash
export WRDS_USERNAME=paul03210
chmod 600 ~/.pgpass
python -m src.data.run_wrds_institutional_pipeline --config configs/wrds.yaml --username "$WRDS_USERNAME" --connection-test
python -m src.data.run_wrds_institutional_pipeline --config configs/wrds.yaml --username "$WRDS_USERNAME" --dry-run --limit-permnos 25
python -m src.data.run_wrds_institutional_pipeline --config configs/wrds.yaml --username "$WRDS_USERNAME" --limit-permnos 25
```

Do not send passwords, `.pgpass`, `.env`, or licensed WRDS rows.
