# v1.4.0 Final Recruiter Packaging Runbook

## Goal

Package the full v1.0–v1.3 project into recruiter-facing final artifacts while preserving limitations, PBO warnings, and licensed WRDS data non-distribution.

## Commands

```bash
pytest -q
python -m src.reporting.run_final_recruiter_packaging --config configs/final_recruiter_packaging.yaml
bash scripts/v1_4_release_check.sh
streamlit run dashboard/app.py
```

## Acceptance

- v1.4 acceptance summary exists and all gates pass.
- Final recruiter package and evidence index are generated.
- Dashboard page `09_Final_Recruiter_Package.py` loads.
- Release notes include not-live-trading and no-WRDS-raw-row language.
