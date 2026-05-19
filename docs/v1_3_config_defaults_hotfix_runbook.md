# v1.3.0 Config Defaults Hotfix Runbook

## Problem

`run_wrds_validation_dashboard_update` failed at config loading with:

```text
KeyError: 'docs_dir'
```

## Fix

The config now explicitly includes:

```yaml
paths:
  docs_dir: docs
  dashboard_page: dashboard/pages/08_WRDS_Institutional.py
```

The loader also supplies safe defaults for `docs_dir` and `dashboard_page` when older configs omit them.

## Commands

```bash
pytest -q
python -m src.reporting.run_wrds_validation_dashboard_update --config configs/wrds_validation_dashboard.yaml
bash scripts/v1_3_release_check.sh
```
