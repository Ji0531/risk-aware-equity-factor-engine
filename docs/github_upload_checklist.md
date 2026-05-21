# GitHub Upload Checklist

Use this before pushing the repository.

## Keep in the repo

- `src/`, `configs/`, `scripts/`, `tests/`, `dashboard/`
- `README.md`
- `demo_outputs/` aggregate CSVs and plots
- `docs/final_wrds_experiment_synthesis.md`

## Keep out of the repo

- `data/`
- `*.duckdb`
- `.env`, `.pgpass`, Streamlit secrets
- WRDS raw rows or security-level licensed files
- local cache files such as `__pycache__`, `.pytest_cache`, `.DS_Store`

## Quick check

```bash
find . -name ".env" -o -name ".pgpass" -o -name "*.duckdb" -o -path "./data/*"
```

That command should not return files before a public push.
