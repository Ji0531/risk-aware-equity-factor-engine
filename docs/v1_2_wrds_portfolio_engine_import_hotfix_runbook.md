# v1.2.0 WRDS Portfolio Engine Import Hotfix Runbook

Apply this patch after the first v1.2 WRDS portfolio/risk scaffold if pytest fails with:

```text
ModuleNotFoundError: No module named 'src.backtest.wrds_portfolio_engine'
```

Run:

```bash
pytest -q
python -m src.backtest.run_wrds_portfolio_risk --config configs/wrds_portfolio_risk.yaml
```

The hotfix does not print or redistribute licensed WRDS rows.
