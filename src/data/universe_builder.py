"""Build a minimal public-only security master for the MVP universe.

The public-only security master is intentionally conservative: it is not a survivorship-free
CRSP universe. It exists to validate the research engine before the WRDS/CRSP/Compustat
extension. This limitation must be disclosed in reports.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.data.config import DEFAULT_UNIVERSE_CONFIG, load_mvp_tickers, load_universe_config
from src.data.database import connect, initialize_database


@dataclass(frozen=True)
class SecurityMasterRow:
    security_id: str
    ticker: str
    exchange: str | None
    share_class: str | None
    sector: str | None
    first_list_date: str | None
    last_list_date: str | None
    is_active: bool
    source: str
    source_timestamp: datetime


def make_security_id(ticker: str) -> str:
    """Create a stable local security id for public-route tickers."""
    normalized = ticker.strip().upper().replace(".", "-")
    return f"US:{normalized}"


def build_public_security_master(config_path: str | Path = DEFAULT_UNIVERSE_CONFIG) -> pd.DataFrame:
    """Construct security_master rows from the configured MVP tickers."""
    universe = load_universe_config(config_path)
    tickers = load_mvp_tickers(config_path)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    first_list_date = universe.get("start_date")
    rows = [
        SecurityMasterRow(
            security_id=make_security_id(ticker),
            ticker=ticker,
            exchange=None,
            share_class="public_mvp_unknown",
            sector=None,
            first_list_date=first_list_date,
            last_list_date=None,
            is_active=True,
            source="configs/universe.yaml",
            source_timestamp=now,
        )
        for ticker in tickers
    ]
    return pd.DataFrame([row.__dict__ for row in rows])


def upsert_security_master(df: pd.DataFrame, db_path: str | Path) -> int:
    """Insert or replace security master rows into DuckDB."""
    if df.empty:
        return 0
    conn = connect(db_path)
    try:
        conn.register("security_master_updates", df)
        conn.execute(
            """
            INSERT OR REPLACE INTO security_master (
                security_id, ticker, exchange, share_class, sector,
                first_list_date, last_list_date, is_active, source, source_timestamp
            )
            SELECT
                security_id, ticker, exchange, share_class, sector,
                CAST(first_list_date AS DATE), CAST(last_list_date AS DATE), is_active,
                source, source_timestamp
            FROM security_master_updates
            """
        )
    finally:
        conn.close()
    return int(len(df))


def main() -> None:
    parser = argparse.ArgumentParser(description="Build public-only security_master from universe config.")
    parser.add_argument("--config", default=str(DEFAULT_UNIVERSE_CONFIG), help="Path to configs/universe.yaml")
    parser.add_argument("--db", default="data/processed/research.duckdb", help="DuckDB database path")
    parser.add_argument("--schema", default="sql/schema.sql", help="Schema path used if db needs initialization")
    parser.add_argument("--write-csv", default="data/interim/security_master_public_mvp.csv")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    df = build_public_security_master(args.config)
    Path(args.write_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.write_csv, index=False)
    count = upsert_security_master(df, args.db)
    print(f"security_master rows upserted: {count}")
    print(f"interim file: {args.write_csv}")


if __name__ == "__main__":
    main()
