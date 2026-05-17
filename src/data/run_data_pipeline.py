"""Week 2 orchestrator for public-only data pipeline."""

from __future__ import annotations

import argparse
import os

from src.data.audit import run_price_pit_audit
from src.data.config import DEFAULT_UNIVERSE_CONFIG, load_project_env
from src.data.database import initialize_database
from src.data.ingest_french_factors import load_french_daily_factors, upsert_factor_benchmarks
from src.data.ingest_macro import DEFAULT_SERIES, ingest_macro_series
from src.data.ingest_prices import ingest_prices
from src.data.universe_builder import build_public_security_master, upsert_security_master


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Run Week 2 public-only data pipeline.")
    parser.add_argument("--vendor", default=os.getenv("DATA_VENDOR", "tiingo"), choices=["tiingo", "alpha_vantage", "yfinance"])
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default=None)
    parser.add_argument("--db", default=os.getenv("RISK_ENGINE_DB_PATH", "data/processed/research.duckdb"))
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--config", default=str(DEFAULT_UNIVERSE_CONFIG))
    parser.add_argument("--tickers", default=None, help="Comma-separated tickers; defaults to config universe.")
    parser.add_argument("--limit", type=int, default=None, help="Limit tickers for smoke tests.")
    parser.add_argument("--sleep-seconds", type=float, default=2.0)
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--backoff-seconds", type=float, default=20.0)
    parser.add_argument("--no-cache", action="store_true", help="Ignore existing raw JSON payloads.")
    parser.add_argument("--continue-on-error", action="store_true", help="Skip failed tickers and continue the rest of the data pipeline.")
    parser.add_argument("--skip-french", action="store_true")
    parser.add_argument("--skip-macro", action="store_true")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)

    sm = build_public_security_master(args.config)
    upsert_security_master(sm, args.db)
    tickers = sm["ticker"].tolist()
    if args.tickers:
        tickers = [x.strip().upper() for x in args.tickers.split(",") if x.strip()]
    if args.limit is not None:
        tickers = tickers[: args.limit]

    key = None
    if args.vendor == "tiingo":
        key = os.getenv("TIINGO_API_KEY")
    elif args.vendor == "alpha_vantage":
        key = os.getenv("ALPHA_VANTAGE_API_KEY")

    prices = ingest_prices(
        tickers=tickers,
        vendor=args.vendor,
        start_date=args.start,
        end_date=args.end,
        db_path=args.db,
        api_key=key,
        sleep_seconds=args.sleep_seconds,
        use_cache=not args.no_cache,
        continue_on_error=args.continue_on_error,
        max_retries=args.max_retries,
        base_backoff_seconds=args.backoff_seconds,
    )
    print(f"pipeline prices rows_written={prices.rows_written}")
    if prices.errors:
        print(f"pipeline prices skipped_tickers={len(prices.errors)}")
        for error in prices.errors:
            print(f"  - {error}")

    if not args.skip_french:
        ff = load_french_daily_factors()
        print(f"pipeline French factor rows_written={upsert_factor_benchmarks(ff, args.db)}")

    if not args.skip_macro:
        fred_key = os.getenv("FRED_API_KEY")
        if fred_key:
            macro, rows = ingest_macro_series(DEFAULT_SERIES, fred_key, args.start, args.end, args.db)
            print(f"pipeline macro rows_written={rows}")
        else:
            print("pipeline macro skipped: FRED_API_KEY not found")

    summary = run_price_pit_audit(args.db, sample_dates=20, sample_securities=20, run_id="week2_pipeline")
    print(f"pipeline PIT audit passed={summary.passed_records}/{summary.total_records}")


if __name__ == "__main__":
    main()
