# v1.4.0 Test Quote Hotfix Runbook

## Issue

`pytest -q` failed during collection with:

```text
SyntaxError: invalid syntax
assert "width="stretch"" in text
```

The failure was caused by nested double quotes in a Python string literal inside `tests/test_v1_4_dashboard_common_import_hotfix.py`.

## Fix

Use a single-quoted outer Python string when asserting that source code contains `width="stretch"`:

```python
assert 'width="stretch"' in text
```

## Commands

```bash
pytest -q
python -m src.reporting.run_final_recruiter_packaging \
  --config configs/final_recruiter_packaging.yaml
bash scripts/v1_4_release_check.sh
```
