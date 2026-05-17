# Week 2 Data Pipeline Runbook

## Purpose

Week 2 builds the public-only data route that validates the engine before the WRDS/CRSP/Compustat extension. The route uses Tiingo as the primary price source, Alpha Vantage as backup, Kenneth French factors for benchmark attribution, and FRED for conservative regime diagnostics.

This is not a survivorship-free institutional universe. Results produced from the public MVP universe must be labelled as platform validation, not live strategy evidence.

## Data sources

- Prices: Tiingo EOD daily prices by default.
- Backup prices: Alpha Vantage daily adjusted, or yfinance fallback.
- Benchmark factors: Kenneth French daily FF5 plus momentum.
- Macro/regime: FRED current/revised observations with conservative release-date metadata. ALFRED/vintage extraction is a future extension.

## Required local secrets

Create `.env` from `.env.example` and fill keys locally. Do not commit `.env` and do not paste keys into ChatGPT.

```bash
cp .env.example .env
nano .env
```

Required for normal Week 2:

```text
DATA_VENDOR=tiingo
TIINGO_API_KEY=<your key>
FRED_API_KEY=<your key>
```

Optional fallback:

```text
ALPHA_VANTAGE_API_KEY=<your key>
```

## Clean Mac/Conda setup

```bash
conda create -n risk-factor python=3.12 -y
conda activate risk-factor
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Do not install project dependencies into `(base)`.

## Smoke test

```bash
python -m src.data.database --init --db data/processed/research.duckdb --schema sql/schema.sql
python -m src.data.universe_builder --db data/processed/research.duckdb --schema sql/schema.sql
pytest -q
```

## Five-ticker API test

```bash
python -m src.data.run_data_pipeline \
  --vendor tiingo \
  --start 2018-01-01 \
  --limit 5 \
  --sleep-seconds 0.5
```

## Full MVP data load

```bash
python -m src.data.run_data_pipeline \
  --vendor tiingo \
  --start 2010-01-01 \
  --sleep-seconds 0.5
```

## Outputs to send back to the project manager

Send only these terminal outputs and summary tables. Do not send API keys.

```bash
python - <<'PY'
import duckdb
con = duckdb.connect('data/processed/research.duckdb')
for table in ['security_master','prices_daily','factor_benchmarks_daily','macro_observations_pti','pit_audit_log']:
    print('\n', table)
    print(con.execute(f'SELECT COUNT(*) AS n FROM {table}').fetchdf())
print('\nprice coverage')
print(con.execute('''
SELECT security_id, MIN(trade_date) AS min_date, MAX(trade_date) AS max_date, COUNT(*) AS n
FROM prices_daily
GROUP BY security_id
ORDER BY n DESC
LIMIT 10
''').fetchdf())
print('\nPIT audit')
print(con.execute('''
SELECT passed, COUNT(*) AS n
FROM pit_audit_log
GROUP BY passed
''').fetchdf())
PY
pytest -q
```

## Week 2 acceptance gate

- `security_master` has the configured MVP tickers.
- `prices_daily` has daily adjusted prices, returns, and dollar volume.
- `factor_benchmarks_daily` has FF5 + MOM + RF.
- `pit_audit_log` has sampled records and all `passed = true`.
- `pytest -q` passes.

