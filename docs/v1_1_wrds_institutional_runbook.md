# v1.1.0 WRDS Institutional Extension Runbook

## Objective

Upgrade the public-only v1.0.0 engine into an institutional route using CRSP,
Compustat, and CCM. This route is designed to address survivorship bias,
corporate-action handling, delisting returns, permanent identifiers, and PIT
fundamental signals.

## Important data policy

Do not commit or share WRDS licensed rows. Terminal summaries should show only
row counts, column counts, PASS/FAIL gates, and file paths. Do not send `.pgpass`,
WRDS password, or raw CSV extracts.

## Commands

```bash
cd ~/Desktop/risk-aware-equity-factor-engine
conda activate risk-factor

pip install -r requirements-wrds.txt
pytest -q

python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --dry-run \
  --limit-permnos 25
```

If the dry run SQL looks reasonable, run a small licensed-data smoke test:

```bash
python -m src.data.run_wrds_institutional_pipeline \
  --config configs/wrds.yaml \
  --username "$WRDS_USERNAME" \
  --limit-permnos 25
```

Then share only this kind of output:

```text
WRDS raw extraction summary
crsp_daily: rows=..., columns=...; licensed rows not printed
ccm_links: rows=..., columns=...; licensed rows not printed
compustat_annual: rows=..., columns=...; licensed rows not printed
compustat_quarterly: rows=..., columns=...; licensed rows not printed

DuckDB upsert summary
security_master: rows_upserted=...
prices_daily: rows_upserted=...
fundamentals_pti: rows_upserted=...
WRDS PIT audit passed=.../...
```

## Acceptance gate

- CRSP daily prices load into `prices_daily` with `security_id = CRSP:<permno>`.
- Delisting returns are included in `ret_adj` when available.
- CCM maps GVKEY to PERMNO for active link windows.
- Compustat fundamentals load into `fundamentals_pti` with `filing_date <= signal_date`.
- Value and quality signals remain disabled in final claims until the PIT fundamentals audit passes.

## Final-report wording

The v1.1.0 route should be described as an institutional extension, not a
replacement for v1.0.0. Public v1.0.0 remains a methodology validation artifact;
WRDS v1.1.0 tests whether the same engine survives better data controls.
