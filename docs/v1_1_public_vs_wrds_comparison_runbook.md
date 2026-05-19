# v1.1 Public-vs-WRDS Comparison Runbook

Purpose: compare the public MVP route and the WRDS institutional route using only derived diagnostics and aggregate summaries.

Run:

```bash
python -m src.reporting.run_wrds_public_comparison --config configs/wrds_comparison.yaml
```

Outputs:

```text
data/processed/wrds_comparison/public_vs_wrds_panel_summary.csv
data/processed/wrds_comparison/public_vs_wrds_ic_comparison.csv
data/processed/wrds_comparison/wrds_pit_audit_summary.csv
data/processed/wrds_comparison/public_vs_wrds_acceptance_summary.csv
data/processed/wrds_comparison/public_vs_wrds_comparison_report.md
```

Do not print or commit licensed WRDS rows. Only aggregate counts and derived diagnostics should be shared.
