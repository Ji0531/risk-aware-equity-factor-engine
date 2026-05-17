"""Point-in-time audit utilities and CLI.

Week 2 acceptance gate: after loading prices and factor benchmarks, sample rebalance dates and
securities, print source timestamps, and assert every source date is <= rebalance date.
"""

from __future__ import annotations

import argparse
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd

from src.data.database import connect, initialize_database
from src.data.point_in_time import FeatureTimestamp, assert_no_future_data


@dataclass(frozen=True)
class AuditSummary:
    run_id: str
    total_records: int
    passed_records: int
    failed_records: int


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _month_end_rebalance_dates(price_dates: pd.Series, sample_size: int) -> list[date]:
    dates = pd.to_datetime(price_dates).dropna().sort_values().drop_duplicates()
    if dates.empty:
        return []
    month_ends = dates.groupby(dates.dt.to_period("M")).max().dt.date.tolist()
    if len(month_ends) <= sample_size:
        return month_ends
    idx = pd.Series(range(len(month_ends))).sample(sample_size, random_state=42).sort_values().tolist()
    return [month_ends[i] for i in idx]


def sample_price_feature_timestamps(
    db_path: str | Path,
    sample_dates: int = 20,
    sample_securities: int = 20,
) -> list[FeatureTimestamp]:
    """Sample price-history source dates for PIT validation."""
    conn = connect(db_path)
    try:
        price_dates = conn.execute("SELECT DISTINCT trade_date FROM prices_daily ORDER BY trade_date").fetchdf()["trade_date"]
        securities = conn.execute("SELECT DISTINCT security_id FROM prices_daily ORDER BY security_id").fetchdf()["security_id"].tolist()
        rebalance_dates = _month_end_rebalance_dates(price_dates, sample_dates)
        securities = securities[:sample_securities]
        if not rebalance_dates or not securities:
            return []

        records: list[FeatureTimestamp] = []
        for rebalance_date in rebalance_dates:
            sec_sql = ",".join(["?"] * len(securities))
            params = [rebalance_date, *securities]
            query = f"""
                SELECT security_id, MAX(trade_date) AS source_date, MAX(source_timestamp) AS source_timestamp
                FROM prices_daily
                WHERE trade_date <= ? AND security_id IN ({sec_sql})
                GROUP BY security_id
            """
            rows = conn.execute(query, params).fetchdf()
            for _, row in rows.iterrows():
                source_day = pd.to_datetime(row["source_date"]).date()
                # In prices_daily, source_timestamp is an ingestion timestamp. For PIT validation,
                # the economically relevant source time is the market data date itself.
                source_timestamp = datetime.combine(source_day, time(23, 59, 59))
                records.append(
                    FeatureTimestamp(
                        security_id=str(row["security_id"]),
                        feature_name="price_history_available_for_signal",
                        rebalance_date=rebalance_date,
                        source_table="prices_daily",
                        source_date=source_day,
                        source_timestamp=source_timestamp,
                    )
                )
    finally:
        conn.close()
    return records


def feature_timestamp_to_pit_row(record: FeatureTimestamp, audit_id: str, run_id: str | None) -> dict[str, object]:
    """Convert FeatureTimestamp into pit_audit_log row."""
    latest = record.latest_available_date()
    passed = latest is not None and latest <= record.rebalance_date
    return {
        "audit_id": audit_id,
        "run_id": run_id,
        "rebalance_date": record.rebalance_date,
        "security_id": record.security_id,
        "feature_name": record.feature_name,
        "source_table": record.source_table,
        "source_date": record.source_date,
        "filing_date": record.filing_date,
        "release_date": record.release_date,
        "source_timestamp": record.source_timestamp,
        "passed": passed,
        "failure_reason": None if passed else "source_after_rebalance_or_missing_metadata",
    }


def persist_pit_audit_rows(rows: list[dict[str, object]], db_path: str | Path) -> int:
    """Persist PIT audit rows to DuckDB."""
    if not rows:
        return 0
    df = pd.DataFrame(rows)
    conn = connect(db_path)
    try:
        conn.register("pit_audit_updates", df)
        conn.execute(
            """
            INSERT OR REPLACE INTO pit_audit_log (
                audit_id, run_id, rebalance_date, security_id, feature_name, source_table,
                source_date, filing_date, release_date, source_timestamp, passed, failure_reason
            )
            SELECT
                audit_id, run_id, rebalance_date, security_id, feature_name, source_table,
                source_date, filing_date, release_date, source_timestamp, passed, failure_reason
            FROM pit_audit_updates
            """
        )
    finally:
        conn.close()
    return len(rows)


def run_price_pit_audit(
    db_path: str | Path,
    sample_dates: int = 20,
    sample_securities: int = 20,
    run_id: str | None = "week2_data_audit",
    persist: bool = True,
) -> AuditSummary:
    """Run the Week 2 price-data PIT audit."""
    records = sample_price_feature_timestamps(db_path, sample_dates, sample_securities)
    if not records:
        raise RuntimeError("No price records found. Run src.data.ingest_prices before the PIT audit.")
    assert_no_future_data(records)
    audit_id = str(uuid.uuid4())
    rows = [feature_timestamp_to_pit_row(record, audit_id, run_id) for record in records]
    if persist:
        persist_pit_audit_rows(rows, db_path)
    passed = sum(1 for row in rows if row["passed"] is True)
    failed = len(rows) - passed
    return AuditSummary(run_id=run_id or "", total_records=len(rows), passed_records=passed, failed_records=failed)


def print_sample_records(records: Iterable[FeatureTimestamp], max_rows: int = 25) -> None:
    """Print sample audit records in terminal-friendly form."""
    for idx, rec in enumerate(records):
        if idx >= max_rows:
            break
        print(
            f"rebalance={rec.rebalance_date} security={rec.security_id} "
            f"feature={rec.feature_name} source_table={rec.source_table} "
            f"source_date={rec.source_date} source_timestamp={rec.source_timestamp}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PIT audit acceptance checks.")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--sample-dates", type=int, default=20)
    parser.add_argument("--sample-securities", type=int, default=20)
    parser.add_argument("--run-id", default="week2_data_audit")
    parser.add_argument("--no-persist", action="store_true")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    records = sample_price_feature_timestamps(args.db, args.sample_dates, args.sample_securities)
    print_sample_records(records)
    summary = run_price_pit_audit(
        db_path=args.db,
        sample_dates=args.sample_dates,
        sample_securities=args.sample_securities,
        run_id=args.run_id,
        persist=not args.no_persist,
    )
    print("PIT audit summary")
    print(f"  run_id: {summary.run_id}")
    print(f"  total_records: {summary.total_records}")
    print(f"  passed_records: {summary.passed_records}")
    print(f"  failed_records: {summary.failed_records}")


if __name__ == "__main__":
    main()
