# v1.1.0 WRDS Compustat field-availability hotfix

This patch fixes a runtime failure in the 25-PERMNO WRDS smoke test where
`comp.fundq` did not expose the `gpq` column.

## Changes

- Adds WRDS metadata introspection through `information_schema.columns`.
- Builds Compustat annual/quarterly SQL using only columns available in the user's WRDS table.
- Falls back from `gpq` to `saleq - cogsq` for quarterly gross profit.
- Falls back from `gp` to `sale - cogs` for annual gross profit.
- Selects optional missing Compustat columns as typed NULLs instead of failing the query.
- Keeps the `fundamentals_pti` schema stable so value/quality signals remain claim-disabled until PIT audit passes.
- Adds regression tests for missing `gpq`.

## Safety

The metadata query returns column names only. It does not print or share licensed WRDS data rows.
