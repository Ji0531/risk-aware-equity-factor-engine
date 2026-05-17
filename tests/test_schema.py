from pathlib import Path

from src.data.database import initialize_database, table_names


def test_schema_initializes_duckdb(tmp_path: Path):
    db_path = tmp_path / "research.duckdb"
    initialize_database(db_path, "sql/schema.sql")
    tables = set(table_names(db_path))
    expected = {
        "security_master",
        "prices_daily",
        "fundamentals_pti",
        "factor_signals_monthly",
        "portfolio_weights",
        "executions",
        "risk_snapshot",
        "pit_audit_log",
    }
    assert expected.issubset(tables)
