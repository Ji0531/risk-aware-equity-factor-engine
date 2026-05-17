# Week 3 Signal Engine Runbook

## Objective

Week 3 converts the Week 2 PIT-audited price data into monthly factor signals and signal diagnostics. The MVP engine uses only features that are available by each month-end rebalance date:

- 12-1 momentum using daily adjusted returns.
- Low volatility using negative realized volatility.
- Liquidity using log rolling dollar volume as a screen/penalty, not an alpha claim.

Value and quality are deliberately disabled until filing-date anchored fundamentals are loaded. WRDS access has been confirmed, so the institutional extension will add Compustat/CCM-based value and quality later rather than faking fundamentals now.

## Commands

```bash
conda activate risk-factor
python -m src.signals.run_signal_pipeline \
  --db data/processed/research.duckdb \
  --config configs/signals.yaml \
  --output-dir data/processed/signals
```

Then inspect the database and diagnostics:

```bash
python - <<'PY'
import duckdb
con = duckdb.connect('data/processed/research.duckdb')
print(con.execute('SELECT COUNT(*) AS n FROM factor_signals_monthly').fetchdf())
print(con.execute('''
SELECT MIN(signal_date) AS min_date, MAX(signal_date) AS max_date,
       COUNT(DISTINCT signal_date) AS n_dates,
       COUNT(DISTINCT security_id) AS n_securities
FROM factor_signals_monthly
''').fetchdf())
print(con.execute('''
SELECT
  AVG(CASE WHEN momentum_z IS NULL THEN 1 ELSE 0 END) AS momentum_missing,
  AVG(CASE WHEN lowvol_z IS NULL THEN 1 ELSE 0 END) AS lowvol_missing,
  AVG(CASE WHEN liquidity_z IS NULL THEN 1 ELSE 0 END) AS liquidity_missing,
  AVG(CASE WHEN composite_score IS NULL THEN 1 ELSE 0 END) AS composite_missing
FROM factor_signals_monthly
''').fetchdf())
PY

ls -lh data/processed/signals
head -20 data/processed/signals/signal_ic_summary.csv
pytest -q
git status --short
```

## Acceptance gate

Week 3 passes when:

1. `pytest -q` passes.
2. `factor_signals_monthly` is populated.
3. `signal_ic_summary.csv`, `quintile_spreads.csv`, `signal_missingness.csv`, `signal_correlations.csv`, and `signal_turnover.csv` exist.
4. Value and quality are clearly marked as deferred, not silently filled with proxy noise.
5. IC/spread results are treated as diagnostics, not as a tuned strategy claim.

## Interpretation discipline

Weak IC is not a failure of the project. It is a research result. The project only fails if weak IC is hidden, tuned away after the fact, or marketed as live-tradable alpha without costs, capacity, and validation.
