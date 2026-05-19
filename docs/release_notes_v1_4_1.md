# GitHub Release Notes — v1.4.1

## Risk-Aware Equity Factor Portfolio Engine — Final Recruiter Polish

**Positioning:** This is not a market-beating claim and not a live-trading claim.

v1.4.1 polishes the final recruiter-facing package after the v1.4.0 release. It improves the README, final recruiter package, resume bullets, interview script, and evidence index. No research logic, WRDS ingestion, or portfolio/risk calculations are changed.

Recommended conclusion: `portfolio_grade_research_platform_supported_with_limitations`.

## Changes

- Rewrote README for a recruiter-first narrative.
- Polished final resume bullets by target role.
- Polished 30-second, 60-second, and 5-minute interview scripts.
- Added a clearer project evidence index.
- Preserved PBO/overfitting warning and no-live-trading language.
- Preserved licensed-data limitations.

## Acceptance

- README contains the final project positioning.
- Resume bullets are role-specific.
- Interview script includes concise and extended versions.
- Evidence index links to the main artifacts.
- Raw WRDS rows are not included in the repository or release assets.
- Licensed WRDS rows are not printed, committed, or attached.

Overall v1.4.1 gate passed: `True` after `scripts/v1_4_1_release_check.sh`.

## Licensed data boundary

Raw WRDS rows are not included in the repository or release assets. Generated `data/processed/` artifacts remain local-only and should not be committed.
