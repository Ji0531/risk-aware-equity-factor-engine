# v1.1.0 WRDS Public-vs-WRDS Comparison Reapply Hotfix

This patch restores the public-vs-WRDS comparison module after the zip was not found locally.

Files:
- configs/wrds_comparison.yaml
- src/reporting/wrds_public_comparison.py
- src/reporting/run_wrds_public_comparison.py
- tests/test_v1_1_wrds_public_comparison.py
- docs/v1_1_public_vs_wrds_comparison_runbook.md
- scripts/wrds_full_and_compare.sh

The comparison module reads only derived signal diagnostics and aggregate count summaries. It does not print licensed WRDS rows.
