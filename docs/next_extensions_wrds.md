# Next Extension Plan — WRDS Institutional Route

## Objective

Move from public-MVP platform validation to institutional-grade equity research infrastructure.

## Confirmed access

WRDS library and SQL probes confirmed access to CRSP, Compustat, and CCM in the terminal workflow. Licensed rows should never be committed or redistributed.

## Next build order

1. CRSP daily/monthly stock extraction.
2. Delisting return and distribution handling.
3. CRSP security master and PERMNO/PERMCO identifiers.
4. Compustat annual/quarterly fundamentals.
5. CCM link-history based PERMNO-GVKEY mapping.
6. Filing-date-aware or conservative lag fundamental PIT table.
7. Value and quality signal activation.
8. Public route vs WRDS route comparison.
9. Updated model validation memo.

## Acceptance gates

- No licensed data committed.
- All WRDS extracts saved under ignored `data/raw/wrds/` or local-only storage.
- Every fundamental feature uses filing date or conservative reporting lag.
- Delisting/corporate action limitations are documented.
- Public-vs-WRDS result differences are explained rather than hidden.
