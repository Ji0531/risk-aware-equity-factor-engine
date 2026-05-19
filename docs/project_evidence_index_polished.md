# Project Evidence Index

This index maps the recruiter-facing claims to concrete repository artifacts. Raw WRDS rows are not included in the repository or release assets. Local generated data under `data/processed` is used only for aggregate diagnostics and must not be committed.

| claim | evidence artifact | why it matters |
| --- | --- | --- |
| Public MVP exists | `docs/final_report.md`, `docs/model_validation_memo.md` | Shows end-to-end public route and validation discipline. |
| WRDS institutional route exists | `docs/v1_1_institutional_report.md` | Documents CRSP/Compustat/CCM route, PIT fundamentals, value/quality activation. |
| WRDS portfolio/risk layer exists | `docs/v1_2_wrds_portfolio_risk_report.md` | Shows portfolio/risk diagnostics and public-vs-WRDS portfolio comparison. |
| WRDS dashboard integration exists | `docs/v1_3_wrds_validation_dashboard_report.md`, `dashboard/pages/08_WRDS_Institutional.py` | Shows dashboard-ready WRDS validation layer. |
| Final recruiter package exists | `docs/final_recruiter_package.md`, `dashboard/pages/09_Final_Recruiter_Package.py` | Shows final evidence index, resume bullets, and interview script. |
| PBO/overfitting warning retained | `docs/final_recruiter_package.md`, `docs/release_notes_v1_4_1.md` | Prevents overclaiming and shows model-risk discipline. |
| Licensed data not redistributed | `.gitignore`, release notes, this file | Raw WRDS rows are not included; `data/processed`, `.env`, `.pgpass`, raw/interim/processed data remain local-only. |

## Data and release hygiene

- `data/processed` contains local generated artifacts and is not a release asset.
- Raw WRDS rows are not included in the repository or release assets.
- `.env` and `.pgpass` are never committed.
- Release assets contain reports, summaries, and acceptance tables only.
