# GitHub Release Notes — v1.1.0

## Risk-Aware Equity Factor Portfolio Engine — Institutional WRDS Extension

**Positioning:** This is not a market-beating claim and not a live-trading claim.

v1.1.0 extends the v1.0.0 public MVP into a WRDS institutional route using CRSP, Compustat, and CCM. It adds PIT fundamentals, value/quality signal activation, and a public-vs-WRDS comparison report.

## New in v1.1.0

- CRSP daily price route with delisting-return-aware adjusted returns.
- CCM linking between CRSP PERMNOs and Compustat GVKEYs.
- Compustat annual/quarterly fundamentals with field-availability fallbacks.
- Filing-date-safe `fundamentals_pti` ingestion and PIT audit.
- WRDS value and quality signal activation.
- Public MVP vs WRDS institutional comparison report.

## Limitations

- Licensed WRDS data are not included in the repository or release assets.
- WRDS signal evidence is not yet a full WRDS portfolio/risk/validation result.
- The correct conclusion remains `institutional_extension_supported_with_limitations`.

## Suggested release assets

- `docs/v1_1_institutional_report.md`
- `docs/v1_1_model_validation_addendum.md`
- `docs/release_notes_v1_1_0.md`
