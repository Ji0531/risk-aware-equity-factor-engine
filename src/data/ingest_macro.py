"""FRED macro data ingestion for conservative regime features.

Important: standard FRED observations can contain revised values. For Week 2, macro data is
stored with explicit release_date metadata and is not allowed to drive alpha claims. The core MVP
regime will start with price-only realized volatility/drawdown; ALFRED/vintage-aware macro is a
future institutional extension.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
import requests

from src.data.config import load_project_env
from src.data.database import connect, initialize_database

FRED_OBSERVATIONS_URL = "https://api.stlouisfed.org/fred/series/observations"
DEFAULT_SERIES = ["DGS10", "DGS3MO", "BAA10Y", "VIXCLS"]


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def fetch_fred_observations(series_id: str, api_key: str, start_date: str, end_date: str | None = None) -> dict[str, Any]:
    """Fetch FRED observations as JSON."""
    params: dict[str, Any] = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start_date,
    }
    if end_date:
        params["observation_end"] = end_date
    response = requests.get(FRED_OBSERVATIONS_URL, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if "observations" not in payload:
        raise RuntimeError(f"Unexpected FRED payload for {series_id}: {payload}")
    return payload


def normalize_fred_observations(
    series_id: str,
    payload: dict[str, Any],
    conservative_lag_days: int = 7,
    source_timestamp: datetime | None = None,
) -> pd.DataFrame:
    """Normalize FRED observations into macro_observations_pti-compatible rows.

    release_date is approximated as observation_date + conservative_lag_days. This is explicit,
    conservative metadata for the MVP; it is not a substitute for ALFRED vintage data.
    """
    source_timestamp = source_timestamp or _utc_now_naive()
    rows: list[dict[str, Any]] = []
    for obs in payload.get("observations", []):
        value_raw = obs.get("value")
        value = pd.to_numeric(value_raw, errors="coerce")
        if pd.isna(value):
            continue
        observation_date = pd.to_datetime(obs["date"]).date()
        realtime_start = obs.get("realtime_start")
        if realtime_start:
            vintage_floor = pd.to_datetime(realtime_start).date()
            release_date = max(observation_date + timedelta(days=conservative_lag_days), vintage_floor)
        else:
            release_date = observation_date + timedelta(days=conservative_lag_days)
        rows.append(
            {
                "series_id": series_id,
                "observation_date": observation_date,
                "release_date": release_date,
                "value": float(value),
                "source": "fred_current_or_realtime_observation",
                "source_timestamp": source_timestamp,
            }
        )
    return pd.DataFrame(rows).sort_values(["series_id", "observation_date", "release_date"])


def upsert_macro_observations(df: pd.DataFrame, db_path: str | Path) -> int:
    """Insert or replace macro rows into DuckDB."""
    if df.empty:
        return 0
    conn = connect(db_path)
    try:
        conn.register("macro_updates", df)
        conn.execute(
            """
            INSERT OR REPLACE INTO macro_observations_pti (
                series_id, observation_date, release_date, value, source, source_timestamp
            )
            SELECT series_id, observation_date, release_date, value, source, source_timestamp
            FROM macro_updates
            """
        )
    finally:
        conn.close()
    return int(len(df))


def ingest_macro_series(
    series_ids: Iterable[str],
    api_key: str,
    start_date: str,
    end_date: str | None,
    db_path: str | Path,
    conservative_lag_days: int = 7,
    dry_run: bool = False,
) -> tuple[pd.DataFrame, int]:
    """Fetch, normalize, and optionally store FRED observations."""
    frames: list[pd.DataFrame] = []
    raw_dir = Path("data/raw/macro/fred")
    raw_dir.mkdir(parents=True, exist_ok=True)
    for series_id in series_ids:
        print(f"fetching FRED {series_id}")
        payload = fetch_fred_observations(series_id, api_key, start_date, end_date)
        (raw_dir / f"{series_id}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        frames.append(normalize_fred_observations(series_id, payload, conservative_lag_days))
    df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    interim_path = Path("data/interim/macro_fred_observations.csv")
    interim_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(interim_path, index=False)
    rows_written = 0 if dry_run else upsert_macro_observations(df, db_path)
    return df, rows_written


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Ingest FRED macro observations for regime diagnostics.")
    parser.add_argument("--series", default=",".join(DEFAULT_SERIES), help="Comma-separated FRED series IDs.")
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default=None)
    parser.add_argument("--db", default=os.getenv("RISK_ENGINE_DB_PATH", "data/processed/research.duckdb"))
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--conservative-lag-days", type=int, default=7)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    api_key = os.getenv("FRED_API_KEY")
    if not api_key:
        raise RuntimeError("FRED_API_KEY is required. Put it in .env, but do not commit or paste it.")
    initialize_database(args.db, args.schema)
    series_ids = [x.strip().upper() for x in args.series.split(",") if x.strip()]
    df, rows_written = ingest_macro_series(
        series_ids=series_ids,
        api_key=api_key,
        start_date=args.start,
        end_date=args.end,
        db_path=args.db,
        conservative_lag_days=args.conservative_lag_days,
        dry_run=args.dry_run,
    )
    print("FRED macro ingestion summary")
    print(f"  series: {series_ids}")
    print(f"  rows_normalized: {len(df)}")
    print(f"  rows_written: {rows_written}")
    print("  note: macro observations are current/revised unless ALFRED/vintage-aware extraction is added.")


if __name__ == "__main__":
    main()
