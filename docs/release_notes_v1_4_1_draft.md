# GitHub Release Notes — v1.4.1

## Risk-Aware Equity Factor Portfolio Engine — Final Recruiter Polish

**Positioning:** This is not a market-beating claim and not a live-trading claim.

v1.4.1 polishes the final recruiter-facing README, role-specific resume bullets, interview script, evidence index, and outreach blurb. The final conclusion remains `portfolio_grade_research_platform_supported_with_limitations`.

## What changed

- Added final Quant Research / Systematic Equity resume bullets.
- Added Portfolio Analyst / Market Risk resume bullets.
- Added Quant Developer resume bullets.
- Added a 60-second interview script and role-specific talking points.
- Added a project evidence index linking README, reports, model validation memos, release notes, dashboard pages, and acceptance summaries.
- Preserved PBO/overfitting warnings and model-risk limitations.

## Data and release limitations

- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS raw rows are not printed, committed, redistributed, or attached.
- `data/processed/`, `data/raw/`, and `data/interim/` are local-only and should not be committed.
- `.env` and `.pgpass` are local-only secrets and should not be committed.
- Results are research diagnostics, not investment advice.
- Any apparent WRDS improvement over the public MVP should be interpreted as stronger data lineage and broader universe coverage, not proof of deployable alpha.

## Acceptance

- README preserves the exact phrase: `not a market-beating claim`.
- README preserves the exact phrase: `not a live-trading`.
- Resume bullets include Quant Research, Systematic Equity, Portfolio Analyst, Market Risk, and Quant Developer framing.
- Evidence index and release notes preserve raw WRDS row and `data/processed` limitations.
- PBO/overfitting warning remains part of the final narrative.
