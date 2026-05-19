# PATCH_MANIFEST_V1_4_1_README_POSITIONING_HOTFIX

Purpose: fix the v1.4.1 final polish static test by making README.md contain the exact recruiter-positioning phrase expected by the test suite.

Files modified:

- README.md
- docs/v1_4_1_readme_positioning_hotfix_runbook.md

Root cause:

The README used Markdown emphasis around the word `not` in `**not** a market-beating claim`. The static test searches for the literal substring `not a market-beating claim`, so the Markdown formatting prevented the exact text match even though the intended positioning was present.

Fix:

Use the plain-language sentence: `This project is not a market-beating claim, not investment advice, and not a live-trading system.`

No research logic, WRDS data, portfolio metrics, or release assets are changed.
