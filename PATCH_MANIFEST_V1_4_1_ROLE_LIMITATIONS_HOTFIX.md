# PATCH MANIFEST — v1.4.1 role and limitations static-test hotfix

## Purpose
Fix v1.4.1 static release-check failures caused by regenerated recruiter docs missing exact role labels and licensed-data limitation language.

## Files
- `src/reporting/final_recruiter_packaging.py`
- `docs/resume_final_bullets.md`
- `docs/interview_final_script.md`
- `docs/project_evidence_index.md`
- `docs/release_notes_v1_4_1.md`
- `docs/v1_4_1_role_limitations_hotfix_runbook.md`

## Gates
- `pytest -q`
- `bash scripts/v1_4_release_check.sh`
- `bash scripts/v1_4_1_release_check.sh`
