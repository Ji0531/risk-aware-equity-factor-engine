# v1.0.0 Release Notes / Release Check Hotfix

## Purpose

Fixes the final release static test failure in `test_release_docs_exist_and_keep_limitations` by making the release notes explicitly state that v1.0.0 is **not a live-trading claim**.

## Files

- `docs/github_release_notes_v1.md`
  - Adds explicit `not a live-trading claim` language.
  - Adds explicit limitation that the release is not live trading advice and not deployable strategy approval.
- `scripts/final_release_check.sh`
  - Keeps the bytecode-cache cleanup and source-only Streamlit width check.
- `tests/test_release_polish_static.py`
  - Keeps the static regression test requiring PBO, limitations, and not-live wording.
- `src/reporting/report_builder.py`
  - Keeps stable fallback PDF metadata.
- `dashboard/app.py`, `dashboard/common.py`
  - Keeps `width="stretch"` compatibility for Streamlit dashboard tables.

## Acceptance

```bash
pytest -q
bash scripts/final_release_check.sh
streamlit run dashboard/app.py
```

Expected:

- No release-notes assertion failure.
- No deprecated `use_container_width` warning from dashboard source.
- No bytecode false positive from `__pycache__`.
