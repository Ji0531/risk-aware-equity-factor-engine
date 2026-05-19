# v1.2.0 WRDS Release Gate Hotfix Runbook

This hotfix fixes a false failed gate in `docs/v1_2_release_acceptance_summary.csv`.
The report already stated that licensed WRDS rows were not printed, committed, or attached, but the release gate required the exact phrase `raw WRDS rows are not included`.

Apply, rerun tests, regenerate the report, and rerun `scripts/v1_2_release_check.sh`.
Only aggregate diagnostics should be committed or released. Do not commit `.env`, `.pgpass`, or `data/processed`.
