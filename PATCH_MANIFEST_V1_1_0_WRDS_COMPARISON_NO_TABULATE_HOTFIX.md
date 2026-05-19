# v1.1.0 WRDS comparison no-tabulate hotfix

## Problem

`pandas.DataFrame.to_markdown()` requires the optional `tabulate` package. Fresh project environments without `tabulate` failed in `test_public_vs_wrds_comparison_writes_outputs` before the public-vs-WRDS comparison could run.

## Fix

- Replace `DataFrame.to_markdown()` calls in `src/reporting/wrds_public_comparison.py` with a dependency-light internal markdown table renderer.
- Add a regression test proving the comparison report can be generated without relying on `tabulate`.
- Preserve licensed-data hygiene: only derived diagnostics and aggregate counts are reported.

## Files

- `src/reporting/wrds_public_comparison.py`
- `tests/test_v1_1_wrds_public_comparison.py`
- `docs/v1_1_wrds_comparison_no_tabulate_hotfix_runbook.md`
