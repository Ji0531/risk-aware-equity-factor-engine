# Recruiter Quickstart

## 30-second summary

This is a portfolio-grade systematic equity research platform. It tests factor ideas through point-in-time data controls, transaction costs, capacity, risk attribution, stress testing, regime overlays, and validation diagnostics. The project has both a public-data MVP and a WRDS institutional route using CRSP, Compustat, and CCM.

## What to click first

1. `README.md`
2. `docs/final_recruiter_package.md`
3. `docs/project_evidence_index.md`
4. `docs/resume_final_bullets.md`
5. `docs/interview_final_script.md`

## What to run locally

```bash
conda activate risk-factor
pytest -q
streamlit run dashboard/app.py
```

## Key caveat

This is not a live-trading strategy and not a market-beating claim. It is a research and model-risk platform. Raw licensed WRDS rows are not included in the repo or release assets.
