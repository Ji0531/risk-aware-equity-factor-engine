# v1.1.0 WRDS comparison no-tabulate hotfix runbook

## Symptom

```text
ModuleNotFoundError: No module named 'tabulate'
ImportError: Missing optional dependency 'tabulate'
```

The failure happens when `public_vs_wrds_comparison_report.md` is built with `DataFrame.to_markdown()`.

## Resolution

Apply this patch, clear Python bytecode caches, run tests, then rerun the comparison.

```bash
find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete
pytest -q
python -m src.reporting.run_wrds_public_comparison --config configs/wrds_comparison.yaml
```

Do not print or commit licensed WRDS rows. Only aggregate counts and derived diagnostics should be shared.
