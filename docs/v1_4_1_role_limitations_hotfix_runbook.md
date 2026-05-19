# v1.4.1 Role and Limitations Hotfix Runbook

This hotfix keeps the v1.4 final recruiter generator aligned with the v1.4.1 static release checks.

## What it fixes

- `docs/resume_final_bullets.md` must contain exact role labels:
  - Quant Research
  - Portfolio / Risk Analyst
  - Quant Developer
- `docs/interview_final_script.md` must contain:
  - 30-second
  - 60-second
  - 5-minute
  - Why not claim alpha
- `docs/project_evidence_index.md` and `docs/release_notes_v1_4_1.md` must state that raw/licensed WRDS rows are not included, and that `data/processed/` remains local-only.

## Commands

```bash
pytest -q
bash scripts/v1_4_release_check.sh
bash scripts/v1_4_1_release_check.sh
```

Do not commit `.env`, `.pgpass`, `data/raw`, `data/interim`, or `data/processed`.
