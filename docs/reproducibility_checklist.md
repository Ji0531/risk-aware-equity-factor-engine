# Reproducibility Checklist

## Environment

- [ ] `conda activate risk-factor`
- [ ] `python --version` is Python 3.11+
- [ ] `pip install -r requirements.txt`
- [ ] `.env` exists locally and is not committed

## Data and artifacts

- [ ] DuckDB initialized with `sql/schema.sql`
- [ ] `prices_daily` populated
- [ ] `factor_benchmarks_daily` populated
- [ ] PIT audit passes
- [ ] Signal artifacts generated
- [ ] Baseline backtest artifacts generated
- [ ] Cost/capacity artifacts generated
- [ ] Optimized portfolio artifacts generated
- [ ] Risk report artifacts generated
- [ ] Regime overlay artifacts generated
- [ ] Validation artifacts generated

## Quality gates

- [ ] `pytest -q` passes
- [ ] Results include gross and net tiers
- [ ] Failure cases are documented
- [ ] Public-only limitations are explicit
- [ ] PBO warning is not hidden
- [ ] Dashboard opens with `streamlit run dashboard/app.py`
- [ ] Final report and model validation memo regenerate with `python -m src.reporting.run_packaging`
