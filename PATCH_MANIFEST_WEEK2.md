# Week 2 Data Pipeline Patch

Apply from the parent directory that contains `risk-aware-equity-factor-engine`:

```bash
unzip -o risk-aware-equity-factor-engine-week2-data-pipeline-patch-only.zip
cd risk-aware-equity-factor-engine
```

Main additions:

- isolated Mac/Conda setup scripts;
- Tiingo, Alpha Vantage, yfinance price ingestion;
- Kenneth French FF5 + momentum factor ingestion;
- FRED macro ingestion with explicit non-vintage limitation;
- public security master builder;
- Week 2 PIT audit CLI and notebook;
- unit tests for ingestion transforms and audit controls.
