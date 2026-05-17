# Week 10 Hotfix: Dashboard import path bootstrap

## Problem

`streamlit run dashboard/app.py` can execute the entrypoint and multipage page scripts with a script-local import path. In that mode, `from dashboard.common` may fail because the repository root is not guaranteed to be on `sys.path`.

Observed error:

```text
ModuleNotFoundError: No module named 'dashboard'
```

## Fix

- Add repository-root and dashboard-directory bootstrapping at the top of `dashboard/app.py` and every `dashboard/pages/*.py` file before importing `dashboard.common`.
- Add `dashboard/pathing.py` as a documented helper for future maintenance.
- Add regression tests that fail if dashboard entrypoints import `dashboard.common` before bootstrapping `sys.path`.

## Files modified

- `dashboard/app.py`
- `dashboard/pages/01_Overview.py`
- `dashboard/pages/02_Signals.py`
- `dashboard/pages/03_Portfolio.py`
- `dashboard/pages/04_Costs_Capacity.py`
- `dashboard/pages/05_Risk.py`
- `dashboard/pages/06_Regime.py`
- `dashboard/pages/07_Validation.py`

## Files added

- `dashboard/pathing.py`
- `tests/test_week10_dashboard_import_path.py`
