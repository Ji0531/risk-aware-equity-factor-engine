# PATCH MANIFEST — v1.3.0 WRDS Validation / Dashboard Integration

Purpose: extend the v1.2 WRDS portfolio/risk outputs into a WRDS-specific validation and dashboard integration layer.

This patch adds:

- WRDS portfolio validation diagnostics: subperiods, cost-tier sensitivity, block bootstrap, public-vs-WRDS portfolio summary.
- WRDS validation acceptance gates.
- Dashboard page for WRDS institutional route artifacts.
- v1.3 validation/report runbook and convenience script.

No licensed WRDS raw rows are printed, saved to docs, or required in release assets. All outputs are aggregate diagnostics derived from local processed artifacts.
