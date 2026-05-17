# v1.0.0 Release Hotfix Manifest

This hotfix addresses final release blockers discovered after the release-polish patch.

## Fixes

1. `scripts/final_release_check.sh`
   - Deletes stale `__pycache__` and `*.pyc` files before static checks.
   - Searches only Python source files for deprecated Streamlit `use_container_width` usage.
   - Avoids false positives from binary bytecode files.

2. `src/reporting/report_builder.py`
   - Makes fallback PDF generation more deterministic by setting stable PDF metadata.
   - This reduces repeated `docs/final_report.pdf` dirty status after packaging reruns.

3. `tests/test_release_polish_static.py`
   - Verifies Streamlit source files no longer use `use_container_width`.
   - Verifies the release check script ignores bytecode caches.
   - Verifies release docs preserve limitations and PBO warning language.

## Acceptance

- `pytest -q` passes.
- `bash scripts/final_release_check.sh` passes.
- `streamlit run dashboard/app.py` opens without `ModuleNotFoundError` and without repeated `use_container_width` warnings after deleting bytecode caches.
- GitHub remote is corrected with `git remote set-url origin ...`.
- `v1.0.0` tag is recreated after this hotfix commit.
