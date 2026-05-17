"""Kenneth French factor benchmark ingestion.

The final report needs factor attribution against FF5 + momentum. This module downloads and
normalizes the daily Fama/French 5 factors and daily momentum factor, then stores them in
factor_benchmarks_daily.
"""

from __future__ import annotations

import argparse
import io
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.request import urlopen

import pandas as pd

from src.data.database import connect, initialize_database

FRENCH_BASE_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp"
FF5_DAILY_FILE = "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip"
MOM_DAILY_FILE = "F-F_Momentum_Factor_daily_CSV.zip"


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def download_zip_bytes(url: str) -> bytes:
    """Download a zipped French Data Library file."""
    with urlopen(url, timeout=60) as response:  # noqa: S310 - controlled public URL
        return response.read()


def first_csv_in_zip(data: bytes) -> str:
    """Return decoded text from the first CSV/TXT-like member in a zip payload."""
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = [name for name in zf.namelist() if name.lower().endswith((".csv", ".txt"))]
        if not names:
            raise ValueError("No CSV/TXT file found in zip payload")
        raw = zf.read(names[0])
    return raw.decode("utf-8", errors="replace")


def parse_french_factor_text(text: str) -> pd.DataFrame:
    """Parse a Kenneth French factor CSV text block.

    Values are converted from percent returns to decimal returns.
    """
    lines = [line.strip() for line in text.splitlines()]
    header_idx = None
    for idx, line in enumerate(lines):
        compact = line.replace(" ", "")
        if "Mkt-RF" in compact or compact.startswith(",Mom") or compact.startswith("DATE,MOM"):
            header_idx = idx
            break
    if header_idx is None:
        raise ValueError("Could not find French factor header row")

    header = [part.strip() for part in lines[header_idx].split(",")]
    if not header[0]:
        header[0] = "factor_date"
    else:
        header[0] = "factor_date"

    rows: list[list[str]] = []
    for line in lines[header_idx + 1 :]:
        if not line:
            break
        first = line.split(",", 1)[0].strip()
        if not (first.isdigit() and len(first) == 8):
            break
        rows.append([part.strip() for part in line.split(",")])

    df = pd.DataFrame(rows, columns=header[: len(rows[0])] if rows else header)
    if df.empty:
        return df
    df["factor_date"] = pd.to_datetime(df["factor_date"], format="%Y%m%d").dt.date
    rename = {col: col.lower().replace("-", "_").replace(" ", "") for col in df.columns}
    rename.update({"mkt_rf": "mkt_rf"})
    df = df.rename(columns=rename)
    for col in df.columns:
        if col != "factor_date":
            df[col] = pd.to_numeric(df[col], errors="coerce") / 100.0
    if "mom" not in df.columns and "mom" in [c.lower() for c in df.columns]:
        df = df.rename(columns={next(c for c in df.columns if c.lower() == "mom"): "mom"})
    return df


def load_french_daily_factors(base_url: str = FRENCH_BASE_URL, raw_dir: str | Path = "data/raw/french_factors") -> pd.DataFrame:
    """Download FF5 and momentum daily factors and return a joined DataFrame."""
    raw_path = Path(raw_dir)
    raw_path.mkdir(parents=True, exist_ok=True)

    ff5_url = f"{base_url}/{FF5_DAILY_FILE}"
    mom_url = f"{base_url}/{MOM_DAILY_FILE}"
    ff5_zip = download_zip_bytes(ff5_url)
    mom_zip = download_zip_bytes(mom_url)
    (raw_path / FF5_DAILY_FILE).write_bytes(ff5_zip)
    (raw_path / MOM_DAILY_FILE).write_bytes(mom_zip)

    ff5 = parse_french_factor_text(first_csv_in_zip(ff5_zip))
    mom = parse_french_factor_text(first_csv_in_zip(mom_zip))
    if "mom" not in mom.columns:
        candidate_cols = [col for col in mom.columns if col != "factor_date"]
        if len(candidate_cols) != 1:
            raise ValueError(f"Could not identify momentum column: {mom.columns.tolist()}")
        mom = mom.rename(columns={candidate_cols[0]: "mom"})
    out = ff5.merge(mom[["factor_date", "mom"]], on="factor_date", how="left")
    out["source"] = "kenneth_french_data_library"
    out["source_timestamp"] = _utc_now_naive()
    expected = ["factor_date", "mkt_rf", "smb", "hml", "rmw", "cma", "mom", "rf", "source", "source_timestamp"]
    for col in expected:
        if col not in out.columns:
            out[col] = pd.NA
    return out[expected].sort_values("factor_date")


def upsert_factor_benchmarks(df: pd.DataFrame, db_path: str | Path) -> int:
    """Insert or replace French factor rows into DuckDB."""
    if df.empty:
        return 0
    conn = connect(db_path)
    try:
        conn.register("french_factor_updates", df)
        conn.execute(
            """
            INSERT OR REPLACE INTO factor_benchmarks_daily (
                factor_date, mkt_rf, smb, hml, rmw, cma, mom, rf, source, source_timestamp
            )
            SELECT factor_date, mkt_rf, smb, hml, rmw, cma, mom, rf, source, source_timestamp
            FROM french_factor_updates
            """
        )
    finally:
        conn.close()
    return int(len(df))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Kenneth French FF5 + momentum daily factors.")
    parser.add_argument("--db", default="data/processed/research.duckdb")
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--base-url", default=FRENCH_BASE_URL)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    df = load_french_daily_factors(args.base_url)
    interim_path = Path("data/interim/french_factors_daily.csv")
    interim_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(interim_path, index=False)
    rows_written = 0 if args.dry_run else upsert_factor_benchmarks(df, args.db)
    print("French factor ingestion summary")
    print(f"  rows_normalized: {len(df)}")
    print(f"  rows_written: {rows_written}")
    print(f"  min_date: {df['factor_date'].min() if not df.empty else None}")
    print(f"  max_date: {df['factor_date'].max() if not df.empty else None}")
    print(f"  interim_path: {interim_path}")


if __name__ == "__main__":
    main()
