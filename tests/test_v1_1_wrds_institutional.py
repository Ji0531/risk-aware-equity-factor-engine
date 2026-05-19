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
