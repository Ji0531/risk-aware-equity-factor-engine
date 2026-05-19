# Draft Release Notes — v1.1.0 WRDS Institutional Extension

## Scope

v1.1.0 adds the institutional data route:

- CRSP daily stock extraction with common-stock filters.
- CRSP delisting-return integration into adjusted returns.
- CCM GVKEY-PERMNO linking.
- Compustat annual and quarterly fundamentals ingestion.
- PIT `fundamentals_pti` loading.
- Value and quality signal utilities after filing-date audit.
- WRDS-safe runbook and tests.

## Positioning

This release is not a live-trading claim. It is a survivorship-aware and
PIT-fundamental extension of the v1.0.0 public MVP research platform.

## Known limitations

- WRDS data are licensed and cannot be included in the repository.
- Industry/sector classification may require additional mapping beyond SIC.
- Filing dates rely on `rdq` where available and conservative lags otherwise.
- Full public-vs-WRDS performance comparison is the next milestone after smoke tests.
