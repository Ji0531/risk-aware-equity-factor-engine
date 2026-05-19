# PATCH_MANIFEST_V1_1_0_INSTITUTIONAL_REPORT_RELEASE

Adds v1.1.0 institutional report generation and release-preparation artifacts.

## Added

- `configs/wrds_report.yaml`
- `src/reporting/institutional_report.py`
- `src/reporting/run_institutional_report_update.py`
- `tests/test_v1_1_institutional_report_update.py`
- `docs/v1_1_institutional_report.md`
- `docs/v1_1_model_validation_addendum.md`
- `docs/release_notes_v1_1_0.md`
- `docs/v1_1_release_checklist.md`
- `scripts/v1_1_release_check.sh`

## Purpose

The patch generates a recruiter-facing v1.1.0 report update from local artifacts without printing licensed WRDS rows. It preserves the project conclusion as an institutional extension and not a live-trading or market-beating claim.
