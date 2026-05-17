# Week 10 Patch Manifest: Packaging, Dashboard, and Report

This patch turns the research engine into a recruiter-facing package.

## Added or modified files

- `dashboard/app.py`
- `dashboard/common.py`
- `dashboard/pages/01_Overview.py`
- `dashboard/pages/02_Signals.py`
- `dashboard/pages/03_Portfolio.py`
- `dashboard/pages/04_Costs_Capacity.py`
- `dashboard/pages/05_Risk.py`
- `dashboard/pages/06_Regime.py`
- `dashboard/pages/07_Validation.py`
- `src/reporting/packaging.py`
- `src/reporting/run_packaging.py`
- `tests/test_week10_reporting_packaging.py`
- `docs/week10_packaging_runbook.md`
- `docs/github_release_checklist.md`
- `scripts/check_release_readiness.py`
- `scripts/build_reporting_package.sh`

## Acceptance gate

Week 10 passes when:

1. `pytest -q` passes.
2. `python -m src.reporting.run_packaging ...` runs successfully.
3. `docs/final_report.md`, `docs/model_validation_memo.md`, `docs/recruiter_readme.md`, `docs/resume_bullets.md`, `docs/interview_pitch.md`, and `docs/github_release_checklist.md` exist.
4. `streamlit run dashboard/app.py` launches and all dashboard pages render without crashing.
5. `docs/release_readiness.csv` has no blocking missing artifacts.
6. The final language says `research_supported_with_limitations`, not live-trading or market-beating claims.
