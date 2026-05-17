# Week 3 Patch Manifest — Signal Engine and Diagnostics

## Modified files

- `configs/signals.yaml`
- `src/signals/preprocess.py`
- `src/signals/composite.py`
- `src/signals/diagnostics.py`

## New files

- `src/signals/pipeline.py`
- `src/signals/run_signal_pipeline.py`
- `tests/test_week3_signal_pipeline.py`
- `tests/test_week3_signal_diagnostics.py`
- `docs/week3_signal_engine_runbook.md`
- `PATCH_MANIFEST_WEEK3.md`

## Purpose

This patch implements the Week 3 MVP signal engine:

- monthly 12-1 momentum signal;
- monthly low-volatility signal;
- monthly liquidity signal;
- cross-sectional winsorization and z-scoring;
- sector-neutral preprocessing with sparse-sector protection;
- composite score construction without optimized signal weights;
- signal diagnostics: missingness, IC/rank IC, quintile spreads, correlations, and turnover.

Value and quality are kept deferred until PIT fundamentals are loaded through WRDS/Compustat/CCM or SEC filing-date anchored data.
