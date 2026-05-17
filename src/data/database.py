"""Database utilities for the risk-aware equity factor engine."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb


def project_root() -> Path:
    """Return repository root assuming this file lives in src/data."""
    return Path(__file__).resolve().parents[2]


def connect(db_path: str | Path) -> duckdb.DuckDBPyConnection:
    """Create a DuckDB connection and ensure the parent directory exists."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(path))


def initialize_database(db_path: str | Path, schema_path: str | Path) -> None:
    """Initialize a DuckDB database from a SQL schema file."""
    schema = Path(schema_path)
    if not schema.exists():
        raise FileNotFoundError(f"Schema file not found: {schema}")
    sql = schema.read_text(encoding="utf-8")
    con = connect(db_path)
    try:
        con.execute(sql)
    finally:
        con.close()


def table_names(db_path: str | Path) -> list[str]:
    """Return user table names in the DuckDB database."""
    con = connect(db_path)
    try:
        rows = con.execute("SHOW TABLES").fetchall()
        return sorted(row[0] for row in rows)
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="DuckDB setup utility")
    parser.add_argument("--init", action="store_true", help="Initialize database from schema")
    parser.add_argument("--db", default="data/processed/research.duckdb", help="DuckDB path")
    parser.add_argument("--schema", default="sql/schema.sql", help="SQL schema path")
    args = parser.parse_args()

    if args.init:
        initialize_database(args.db, args.schema)
        print(f"Initialized DuckDB database at {args.db}")
        print("Tables:", ", ".join(table_names(args.db)))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
