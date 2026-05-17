# Release polish and Streamlit width deprecation fix

This patch finalizes the recruiting-ready repository after Week 10.

## Changes

- Removes Streamlit `use_container_width=True` deprecation warnings by replacing them with `width="stretch"`.
- Adds a GitHub Actions CI workflow that installs dependencies and runs `pytest -q`.
- Adds a release checklist and recruiter-facing release notes.
- Adds an interview Q&A bank and one-page project summary.
- Adds a final local release check script.
- Adds static tests that enforce: no deprecated Streamlit width parameter, release docs exist, and CI workflow is present.

## Files

```text
.github/workflows/ci.yml
PATCH_MANIFEST_RELEASE_POLISH.md
dashboard/app.py
dashboard/common.py
docs/github_release_notes_v1.md
docs/recruiter_one_pager.md
docs/interview_qa_bank.md
docs/next_extensions_wrds.md
scripts/final_release_check.sh
tests/test_release_polish_static.py
```

## Notes

This patch does not modify strategy results. It is packaging and compatibility polish only.
