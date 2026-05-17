# Decision Log

| Date | Decision | Rationale | Consequence |
|---|---|---|---|
| 2026-05-17 | Use public-only MVP route first | Builds a working project before WRDS dependency | Must disclose survivorship and vendor limitations |
| 2026-05-17 | Use DuckDB for local database | Reproducible, lightweight, SQL-friendly | PostgreSQL remains stretch |
| 2026-05-17 | Defer value and quality until PIT fundamentals are available | Avoid faking unavailable fundamentals | MVP begins with price/volume signals only |
| 2026-05-17 | Treat regime as risk overlay, not alpha | Reduces overfitting risk | Regime module comes after baseline, costs, and risk |
| 2026-05-17 | Build costs/capacity before optimizer | Prevents gross-only backtest story | Every result table must eventually include cost tiers |
