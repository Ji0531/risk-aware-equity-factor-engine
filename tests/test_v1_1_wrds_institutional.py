from __future__ import annotations

import pandas as pd
import pytest

from src.data.wrds_institutional import (
    WRDSInstitutionalConfig,
    build_crsp_daily_sql,
    normalize_compustat_fundamentals,
    normalize_crsp_daily,
    normalize_ccm_links,
    wrds_pit_audit,
)
from src.signals.fundamental_signals import add_value_quality_signals, assert_fundamental_pit_alignment


def _cfg() -> WRDSInstitutionalConfig:
    return WRDSInstitutionalConfig(
        db_path="data/processed/research.duckdb",
        raw_dir="data/raw/wrds",
        interim_dir="data/interim/wrds",
        processed_dir="data/processed/wrds",
        start_date="2010-01-01",
        end_date="2020-12-31",
        crsp_daily_table="crsp.dsf",
        crsp_names_table="crsp.stocknames",
        crsp_delist_table="crsp.dsedelist",
        compustat_annual_table="comp.funda",
        compustat_quarterly_table="comp.fundq",
        ccm_link_table="crsp.ccmxpf_lnkhist",
        share_codes=(10, 11),
        exchange_codes=(1, 2, 3),
        linktypes=("LC", "LU"),
        linkprim=("P", "C"),
        fallback_annual_lag_days=90,
        fallback_quarterly_lag_days=45,
    )


def test_crsp_sql_uses_common_stock_filters_and_delist_join() -> None:
    sql = build_crsp_daily_sql(_cfg(), limit_permnos=10).lower()
    assert "crsp.dsf" in sql
    assert "crsp.stocknames" in sql
    assert "crsp.dsedelist" in sql
    assert "shrcd in (10, 11)" in sql
    assert "exchcd in (1, 2, 3)" in sql
    assert "limit 10" in sql


def test_normalize_crsp_daily_includes_delisting_return() -> None:
    raw = pd.DataFrame(
        {
            "permno": [10001, 10001],
            "trade_date": ["2020-01-02", "2020-01-03"],
            "ticker": ["ABC", "ABC"],
            "raw_prc": [10.0, -9.0],
            "close_price": [10.0, 9.0],
            "volume": [1000, 1000],
            "shares_out": [100, 100],
            "ret": [0.01, -0.10],
            "dlret": [None, -0.50],
            "cfacpr": [1.0, 1.0],
            "cfacshr": [1.0, 1.0],
        }
    )
    out = normalize_crsp_daily(raw)
    final = out.loc[out["trade_date"].astype(str) == "2020-01-03", "ret_adj"].iloc[0]
    assert final == pytest.approx((1 - 0.10) * (1 - 0.50) - 1)
    assert out["security_id"].iloc[0] == "CRSP:10001"


def test_compustat_fallback_filing_date_and_ccm_mapping() -> None:
    comp = pd.DataFrame(
        {
            "gvkey": ["001000"],
            "fiscal_period_end": ["2020-12-31"],
            "rdq": [None],
            "total_assets": [100.0],
            "total_liab": [40.0],
            "revenue": [200.0],
            "gross_profit": [80.0],
            "operating_income": [20.0],
            "net_income": [10.0],
            "capex": [5.0],
            "cfo": [12.0],
            "common_equity": [60.0],
            "shareholders_equity": [60.0],
            "deferred_taxes": [2.0],
            "preferred_stock_redemption": [1.0],
            "preferred_stock_liquidating": [None],
            "preferred_stock": [None],
        }
    )
    links = normalize_ccm_links(
        pd.DataFrame(
            {
                "gvkey": ["001000"],
                "permno": [10001],
                "linktype": ["LC"],
                "linkprim": ["P"],
                "linkdt": ["2000-01-01"],
                "linkenddt": [None],
            }
        )
    )
    out = normalize_compustat_fundamentals(comp, links, fallback_lag_days=90, source_form="10-K")
    assert len(out) == 1
    assert out["security_id"].iloc[0] == "CRSP:10001"
    assert str(out["filing_date"].iloc[0]) == "2021-03-31"
    assert out["book_equity"].iloc[0] == pytest.approx(61.0)


def test_wrds_pit_audit_detects_only_eligible_filing_dates() -> None:
    fundamentals = pd.DataFrame(
        {
            "security_id": ["CRSP:10001", "CRSP:10001"],
            "filing_date": ["2020-03-01", "2021-03-01"],
            "fiscal_period_end": ["2019-12-31", "2020-12-31"],
        }
    )
    audit = wrds_pit_audit(fundamentals, ["2020-06-30"])
    assert len(audit) == 1
    assert audit["source_timestamp"].astype(str).iloc[0] == "2020-03-01"
    assert audit["passed"].all()




def test_wrds_pit_audit_accepts_datetimearray_rebalance_dates() -> None:
    fundamentals = pd.DataFrame(
        {
            "security_id": ["CRSP:10001", "CRSP:10002"],
            "filing_date": ["2020-03-01", "2020-03-15"],
            "fiscal_period_end": ["2019-12-31", "2019-12-31"],
        }
    )
    # This mimics the failure mode produced by pd.to_datetime(...).unique(),
    # which returns a DatetimeArray without a sort_values method.
    rebalance_dates = pd.to_datetime(pd.Series(["2020-06-30", "2020-04-30", "2020-06-30"])).unique()
    audit = wrds_pit_audit(fundamentals, rebalance_dates)
    assert not audit.empty
    assert audit["passed"].all()
    assert audit["rebalance_date"].astype(str).min() == "2020-04-30"


def test_wrds_pit_audit_returns_empty_for_missing_rebalance_dates() -> None:
    fundamentals = pd.DataFrame(
        {
            "security_id": ["CRSP:10001"],
            "filing_date": ["2020-03-01"],
            "fiscal_period_end": ["2019-12-31"],
        }
    )
    audit = wrds_pit_audit(fundamentals, [None, pd.NaT])
    assert audit.empty
    assert list(audit.columns) == ["rebalance_date", "security_id", "feature", "source_timestamp", "passed"]


def test_fundamental_signal_pit_alignment_guard() -> None:
    bad = pd.DataFrame({"signal_date": ["2020-01-31"], "filing_date": ["2020-02-01"]})
    with pytest.raises(AssertionError):
        assert_fundamental_pit_alignment(bad)


def test_value_quality_signal_generation() -> None:
    frame = pd.DataFrame(
        {
            "signal_date": ["2021-06-30", "2021-06-30", "2021-06-30"],
            "security_id": ["A", "B", "C"],
            "filing_date": ["2021-03-01", "2021-03-01", "2021-03-01"],
            "book_equity": [100.0, 80.0, 50.0],
            "market_cap": [200.0, 400.0, 100.0],
            "total_assets": [200.0, 200.0, 200.0],
            "gross_profit": [100.0, 50.0, 25.0],
            "accruals": [0.0, 10.0, 20.0],
            "leverage": [0.2, 0.4, 0.6],
        }
    )
    out = add_value_quality_signals(frame)
    assert {"value_raw", "quality_raw", "value_z", "quality_z"}.issubset(out.columns)
    assert out["quality_z"].notna().sum() == 3


def test_crsp_sql_uses_wrds_stocknames_nameenddt_column() -> None:
    sql = build_crsp_daily_sql(_cfg(), limit_permnos=10).lower()
    assert "names.nameenddt" in sql
    assert "names.nameendt" not in sql


def test_compustat_annual_sql_does_not_assume_rdq_column() -> None:
    from src.data.wrds_institutional import build_compustat_annual_sql

    sql = build_compustat_annual_sql(_cfg(), limit_gvkeys=["001000"]).lower()
    assert "cast(null as date) as rdq" in sql


def test_wrds_pit_audit_insert_matches_v1_schema(tmp_path) -> None:
    import duckdb
    from src.data.wrds_institutional import insert_wrds_pit_audit_log

    db_path = tmp_path / "audit.duckdb"
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE pit_audit_log (
            audit_id TEXT NOT NULL,
            run_id TEXT,
            rebalance_date DATE NOT NULL,
            security_id TEXT NOT NULL,
            feature_name TEXT NOT NULL,
            source_table TEXT NOT NULL,
            source_date DATE,
            filing_date DATE,
            release_date DATE,
            source_timestamp TIMESTAMP,
            passed BOOLEAN NOT NULL,
            failure_reason TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (audit_id, rebalance_date, security_id, feature_name)
        )
        """
    )
    audit = pd.DataFrame(
        {
            "rebalance_date": ["2021-06-30"],
            "security_id": ["CRSP:10001"],
            "feature": ["fundamentals_pti"],
            "source_timestamp": ["2021-03-31"],
            "passed": [True],
        }
    )
    inserted = insert_wrds_pit_audit_log(con, audit, run_id="test_wrds")
    assert inserted == 1
    result = con.execute(
        "SELECT run_id, feature_name, source_table, filing_date, passed FROM pit_audit_log"
    ).fetchdf()
    assert result.loc[0, "run_id"] == "test_wrds"
    assert result.loc[0, "feature_name"] == "fundamentals_pti"
    assert result.loc[0, "source_table"] == "fundamentals_pti"
    assert str(result.loc[0, "filing_date"])[:10] == "2021-03-31"
    assert bool(result.loc[0, "passed"])
    con.close()


def test_compustat_quarterly_sql_falls_back_when_gpq_missing() -> None:
    from src.data.wrds_institutional import build_compustat_quarterly_sql

    available = {
        "gvkey",
        "datadate",
        "fyearq",
        "fqtr",
        "rdq",
        "atq",
        "ltq",
        "saleq",
        "cogsq",
        "oibdpq",
        "niq",
        "ceqq",
        "seqq",
        "pstkq",
    }
    sql = build_compustat_quarterly_sql(_cfg(), limit_gvkeys=["001000"], available_columns=available).lower()
    assert "gpq as gross_profit" not in sql
    assert "(saleq - cogsq) as gross_profit" in sql
    assert "cast(null as double precision) as capex" in sql


def test_compustat_quarterly_sql_preserves_gpq_when_available() -> None:
    from src.data.wrds_institutional import build_compustat_quarterly_sql

    available = {"gvkey", "datadate", "gpq", "saleq"}
    sql = build_compustat_quarterly_sql(_cfg(), limit_gvkeys=["001000"], available_columns=available).lower()
    assert "gpq as gross_profit" in sql


def test_compustat_table_column_metadata_split() -> None:
    from src.data.wrds_institutional import _split_wrds_table

    assert _split_wrds_table("comp.fundq") == ("comp", "fundq")
    with pytest.raises(ValueError):
        _split_wrds_table("fundq")
