# PATCH_MANIFEST_V1_4_1_FINAL_POLISH

## Purpose
Final recruiter-facing polish after the v1.4.0 release. This patch does not change research logic or WRDS data pipelines. It improves the public README, final recruiter package, resume bullets, interview script, and evidence index while preserving the limitations and no-live-trading language.

## Files
- README.md
- docs/final_recruiter_package.md
- docs/resume_final_bullets.md
- docs/interview_final_script.md
- docs/project_evidence_index.md
- docs/release_notes_v1_4_1.md
- tests/test_v1_4_1_final_polish_static.py
- scripts/v1_4_1_release_check.sh

## Safety
- No raw WRDS rows are included.
- No data/processed, data/raw, data/interim, .env, or .pgpass files should be committed.
- This is not a market-beating claim and not a live-trading claim.
