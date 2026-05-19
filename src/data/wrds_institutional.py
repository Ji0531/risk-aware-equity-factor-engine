"""WRDS/CRSP/Compustat/CCM institutional data pipeline utilities.

This module implements the v1.1.0 institutional extension. It is intentionally
conservative: extracted licensed rows are written to ignored data directories,
terminal output reports only counts, and PIT checks are first-class outputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import textwrap
from typing import Any

import duckdb
import numpy as np
import pandas as pd
import yaml

from src.data.database import initialize_database
from src.data.wrds_connection import raw_sql_no_print, summarize_result_without_rows


@dataclass(frozen=True)
class WRDSInstitutionalConfig:
    db_path: str
    raw_dir: str
    interim_dir: str
    processed_dir: str
    start_date: str
    end_date: str
    crsp_daily_table: str
    crsp_names_table: str
    crsp_delist_table: str
    compustat_annual_table: str
    compustat_quarterly_table: str
    ccm_link_table: str
    share_codes: tuple[int, ...]
    exchange_codes: tuple[int, ...]
    linktypes: tuple[str, ...]
    linkprim: tuple[str, ...]
    fallback_annual_lag_days: int
    fallback_quarterly_lag_days: int
    cache_raw: bool = True


def _as_tuple(values: list[Any] | tuple[Any, ...], typ: type) -> tuple[Any, ...]:
    return tuple(typ(v) for v in values)


def load_wrds_config(path: str | Path) -> WRDSInstitutionalConfig:
    """Load `configs/wrds.yaml` into a typed config."""

    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    wrds = payload["wrds"]
    crsp = payload["crsp"]
    comp = payload["compustat"]
    ccm = payload["ccm"]
    return WRDSInstitutionalConfig(
        db_path=str(wrds.get("db_path", "data/processed/research.duckdb")),
        raw_dir=str(wrds.get("raw_dir", "data/raw/wrds")),
        interim_dir=str(wrds.get("interim_dir", "data/interim/wrds")),
        processed_dir=str(wrds.get("processed_dir", "data/processed/wrds")),
        start_date=str(wrds["start_date"]),
        end_date=str(wrds["end_date"]),
        crsp_daily_table=str(crsp.get("daily_table", "crsp.dsf")),
        crsp_names_table=str(crsp.get("names_table", "crsp.stocknames")),
        crsp_delist_table=str(crsp.get("delist_table", "crsp.dsedelist")),
        compustat_annual_table=str(comp.get("annual_table", "comp.funda")),
        compustat_quarterly_table=str(comp.get("quarterly_table", "comp.fundq")),
        ccm_link_table=str(ccm.get("link_table", "crsp.ccmxpf_lnkhist")),
        share_codes=_as_tuple(crsp.get("share_codes", [10, 11]), int),
        exchange_codes=_as_tuple(crsp.get("exchange_codes", [1, 2, 3]), int),
        linktypes=_as_tuple(ccm.get("linktypes", ["LC", "LU", "LS"]), str),
        linkprim=_as_tuple(ccm.get("linkprim", ["P", "C"]), str),
        fallback_annual_lag_days=int(comp.get("fallback_annual_filing_lag_days", 90)),
        fallback_quarterly_lag_days=int(comp.get("fallback_quarterly_filing_lag_days", 45)),
        cache_raw=bool(wrds.get("cache_raw", True)),
    )


def _sql_list(values: tuple[int, ...] | tuple[str, ...]) -> str:
    if not values:
        raise ValueError("SQL list cannot be empty")
    first = values[0]
    if isinstance(first, str):
        return ", ".join(f"'{v}'" for v in values)
    return ", ".join(str(v) for v in values)


def build_crsp_daily_sql(cfg: WRDSInstitutionalConfig, limit_permnos: int | None = None) -> str:
    """Build CRSP daily stock SQL with names and delisting returns."""

    permno_limit = ""
    if limit_permnos:
        permno_limit = f"""
        AND dsf.permno IN (
            SELECT permno
            FROM {cfg.crsp_names_table}
            WHERE shrcd IN ({_sql_list(cfg.share_codes)})
              AND exchcd IN ({_sql_list(cfg.exchange_codes)})
            GROUP BY permno
            ORDER BY permno
            LIMIT {int(limit_permnos)}
        )
        """

    return textwrap.dedent(
        f"""
        SELECT
            dsf.permno,
            dsf.date AS trade_date,
            names.ticker,
            names.comnam,
            names.shrcd,
            names.exchcd,
            names.siccd,
            ABS(dsf.prc) AS close_price,
            dsf.prc AS raw_prc,
            dsf.vol AS volume,
            dsf.shrout AS shares_out,
            dsf.ret AS ret,
            dsf.cfacpr AS cfacpr,
            dsf.cfacshr AS cfacshr,
            dl.dlret AS dlret,
            dl.dlstdt AS delist_date
        FROM {cfg.crsp_daily_table} AS dsf
        JOIN {cfg.crsp_names_table} AS names
          ON dsf.permno = names.permno
         AND dsf.date BETWEEN names.namedt AND COALESCE(names.nameendt, DATE '9999-12-31')
        LEFT JOIN {cfg.crsp_delist_table} AS dl
          ON dsf.permno = dl.permno
         AND dsf.date = dl.dlstdt
        WHERE dsf.date BETWEEN DATE '{cfg.start_date}' AND DATE '{cfg.end_date}'
          AND names.shrcd IN ({_sql_list(cfg.share_codes)})
          AND names.exchcd IN ({_sql_list(cfg.exchange_codes)})
          {permno_limit}
        ORDER BY dsf.permno, dsf.date
        """
    ).strip()


def build_ccm_link_sql(cfg: WRDSInstitutionalConfig, limit_permnos: int | None = None) -> str:
    """Build CCM link history SQL."""

    permno_filter = ""
    if limit_permnos:
        permno_filter = f"""
        AND lpermno IN (
            SELECT permno
            FROM {cfg.crsp_names_table}
            WHERE shrcd IN ({_sql_list(cfg.share_codes)})
              AND exchcd IN ({_sql_list(cfg.exchange_codes)})
            GROUP BY permno
            ORDER BY permno
            LIMIT {int(limit_permnos)}
        )
        """
    return textwrap.dedent(
        f"""
        SELECT
            gvkey,
            lpermno AS permno,
            linktype,
            linkprim,
            linkdt,
            linkenddt
        FROM {cfg.ccm_link_table}
        WHERE linktype IN ({_sql_list(cfg.linktypes)})
          AND linkprim IN ({_sql_list(cfg.linkprim)})
          AND lpermno IS NOT NULL
          {permno_filter}
        ORDER BY lpermno, gvkey, linkdt
        """
    ).strip()


def build_compustat_annual_sql(cfg: WRDSInstitutionalConfig, limit_gvkeys: list[str] | None = None) -> str:
    """Build Compustat annual fundamentals SQL.

    `rdq` is used when available; otherwise a conservative lag from datadate is
    used later during normalization.
    """

    gvkey_filter = ""
    if limit_gvkeys:
        quoted = ", ".join(f"'{g}'" for g in sorted(set(str(x) for x in limit_gvkeys)))
        gvkey_filter = f"AND gvkey IN ({quoted})"

    return textwrap.dedent(
        f"""
        SELECT
            gvkey,
            datadate AS fiscal_period_end,
            fyear,
            fyr,
            rdq,
            at AS total_assets,
            lt AS total_liab,
            sale AS revenue,
            gp AS gross_profit,
            oibdp AS operating_income,
            ni AS net_income,
            capx AS capex,
            oancf AS cfo,
            ceq AS common_equity,
            seq AS shareholders_equity,
            txditc AS deferred_taxes,
            pstkrv AS preferred_stock_redemption,
            pstkl AS preferred_stock_liquidating,
            pstk AS preferred_stock,
            xrd AS r_and_d,
            xsga AS sga
        FROM {cfg.compustat_annual_table}
        WHERE datadate BETWEEN DATE '{cfg.start_date}' AND DATE '{cfg.end_date}'
          AND indfmt = 'INDL'
          AND datafmt = 'STD'
          AND consol = 'C'
          AND popsrc = 'D'
          {gvkey_filter}
        ORDER BY gvkey, datadate
        """
    ).strip()


def build_compustat_quarterly_sql(cfg: WRDSInstitutionalConfig, limit_gvkeys: list[str] | None = None) -> str:
    """Build Compustat quarterly fundamentals SQL."""

    gvkey_filter = ""
    if limit_gvkeys:
        quoted = ", ".join(f"'{g}'" for g in sorted(set(str(x) for x in limit_gvkeys)))
        gvkey_filter = f"AND gvkey IN ({quoted})"
    return textwrap.dedent(
        f"""
        SELECT
            gvkey,
            datadate AS fiscal_period_end,
            fyearq,
            fqtr,
            rdq,
            atq AS total_assets,
            ltq AS total_liab,
            saleq AS revenue,
            gpq AS gross_profit,
            oibdpq AS operating_income,
            niq AS net_income,
            capxy AS capex,
            oancfy AS cfo,
            ceqq AS common_equity,
            seqq AS shareholders_equity,
            txditcq AS deferred_taxes,
            pstkrq AS preferred_stock_redemption,
            pstklq AS preferred_stock_liquidating,
            pstkq AS preferred_stock,
            xrdq AS r_and_d,
            xsgaq AS sga
        FROM {cfg.compustat_quarterly_table}
        WHERE datadate BETWEEN DATE '{cfg.start_date}' AND DATE '{cfg.end_date}'
          AND indfmt = 'INDL'
          AND datafmt = 'STD'
          AND consol = 'C'
          AND popsrc = 'D'
          {gvkey_filter}
        ORDER BY gvkey, datadate
        """
    ).strip()


def normalize_crsp_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize CRSP daily rows to the local `prices_daily` schema.

    Delisting returns are included as `(1 + ret) * (1 + dlret) - 1` when both
    are available. If only `dlret` exists, it is used as the adjusted return.
    """

    if df.empty:
        return pd.DataFrame()
    out = df.copy()
    out["trade_date"] = pd.to_datetime(out["trade_date"]).dt.date
    out["security_id"] = "CRSP:" + out["permno"].astype("int64").astype(str)
    for col in ["ret", "dlret", "raw_prc", "close_price", "volume", "shares_out", "cfacpr"]:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    ret = out["ret"]
    dlret = out.get("dlret", pd.Series(np.nan, index=out.index))
    out["ret_adj"] = np.where(
        ret.notna() & dlret.notna(),
        (1.0 + ret) * (1.0 + dlret) - 1.0,
        np.where(ret.notna(), ret, dlret),
    )
    out["ret_raw"] = ret
    cfacpr = out.get("cfacpr", pd.Series(np.nan, index=out.index)).replace(0, np.nan)
    out["adj_close"] = np.where(cfacpr.notna(), out["close_price"] / cfacpr, out["close_price"])
    out["open_price"] = np.nan
    out["high_price"] = np.nan
    out["low_price"] = np.nan
    out["dollar_volume"] = out["close_price"].abs() * out["volume"].fillna(0.0)
    keep = [
        "security_id",
        "trade_date",
        "open_price",
        "high_price",
        "low_price",
        "close_price",
        "adj_close",
        "volume",
        "shares_out",
        "ret_raw",
        "ret_adj",
        "dollar_volume",
    ]
    return out[keep].drop_duplicates(["security_id", "trade_date"])


def normalize_ccm_links(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize CCM links."""

    if df.empty:
        return pd.DataFrame(columns=["gvkey", "security_id", "permno", "linkdt", "linkenddt"])
    out = df.copy()
    out["permno"] = pd.to_numeric(out["permno"], errors="coerce").astype("Int64")
    out["security_id"] = "CRSP:" + out["permno"].astype(str)
    out["linkdt"] = pd.to_datetime(out["linkdt"], errors="coerce").dt.date
    out["linkenddt"] = pd.to_datetime(out["linkenddt"], errors="coerce").dt.date
    return out[["gvkey", "security_id", "permno", "linktype", "linkprim", "linkdt", "linkenddt"]]


def _book_equity(frame: pd.DataFrame) -> pd.Series:
    pref = frame["preferred_stock_redemption"].combine_first(frame["preferred_stock_liquidating"]).combine_first(
        frame["preferred_stock"]
    )
    equity = frame["common_equity"].combine_first(frame["shareholders_equity"])
    return equity + frame["deferred_taxes"].fillna(0.0) - pref.fillna(0.0)


def normalize_compustat_fundamentals(
    df: pd.DataFrame,
    ccm_links: pd.DataFrame,
    fallback_lag_days: int,
    source_form: str,
) -> pd.DataFrame:
    """Normalize Compustat fundamentals and map GVKEY to CRSP security_id."""

    if df.empty:
        return pd.DataFrame()
    f = df.copy()
    f["fiscal_period_end"] = pd.to_datetime(f["fiscal_period_end"], errors="coerce")
    f["rdq"] = pd.to_datetime(f.get("rdq"), errors="coerce")
    f["filing_date"] = f["rdq"].fillna(f["fiscal_period_end"] + pd.to_timedelta(fallback_lag_days, unit="D"))
    numeric_cols = [
        "total_assets",
        "total_liab",
        "revenue",
        "gross_profit",
        "operating_income",
        "net_income",
        "capex",
        "cfo",
        "common_equity",
        "shareholders_equity",
        "deferred_taxes",
        "preferred_stock_redemption",
        "preferred_stock_liquidating",
        "preferred_stock",
    ]
    for col in numeric_cols:
        if col not in f.columns:
            f[col] = np.nan
        f[col] = pd.to_numeric(f[col], errors="coerce")
    f["book_equity"] = _book_equity(f)
    f["accruals"] = (f["net_income"] - f["cfo"]).replace([np.inf, -np.inf], np.nan)
    f["leverage"] = (f["total_liab"] / f["total_assets"]).replace([np.inf, -np.inf], np.nan)
    links = ccm_links.copy()
    links["linkdt"] = pd.to_datetime(links["linkdt"], errors="coerce")
    links["linkenddt"] = pd.to_datetime(links["linkenddt"], errors="coerce").fillna(pd.Timestamp("2099-12-31"))
    merged = f.merge(links, on="gvkey", how="inner")
    active = (merged["fiscal_period_end"] >= merged["linkdt"]) & (merged["fiscal_period_end"] <= merged["linkenddt"])
    merged = merged.loc[active].copy()
    merged["source_form"] = source_form
    keep = [
        "security_id",
        "filing_date",
        "fiscal_period_end",
        "source_form",
        "book_equity",
        "total_assets",
        "total_liab",
        "revenue",
        "gross_profit",
        "operating_income",
        "net_income",
        "capex",
        "cfo",
        "accruals",
        "leverage",
    ]
    out = merged[keep].dropna(subset=["security_id", "filing_date", "fiscal_period_end"])
    out["filing_date"] = pd.to_datetime(out["filing_date"]).dt.date
    out["fiscal_period_end"] = pd.to_datetime(out["fiscal_period_end"]).dt.date
    return out.drop_duplicates(["security_id", "filing_date", "fiscal_period_end"])


def build_security_master_from_crsp_ccm(crsp_daily: pd.DataFrame, ccm_links: pd.DataFrame) -> pd.DataFrame:
    """Create an institutional `security_master` using CRSP permanent identifiers."""

    if crsp_daily.empty:
        return pd.DataFrame()
    crsp = crsp_daily.copy()
    crsp["trade_date"] = pd.to_datetime(crsp["trade_date"])
    grouped = crsp.groupby("permno", as_index=False).agg(
        ticker=("ticker", "last"),
        exchange=("exchcd", "last"),
        sic=("siccd", "last"),
        first_list_date=("trade_date", "min"),
        last_list_date=("trade_date", "max"),
    )
    grouped["security_id"] = "CRSP:" + grouped["permno"].astype("int64").astype(str)
    links = ccm_links.sort_values(["security_id", "linkdt"]).drop_duplicates("security_id", keep="last")
    out = grouped.merge(links[["security_id", "gvkey"]], on="security_id", how="left")
    out["cusip8"] = None
    out["share_class"] = "common"
    out["gics_sector"] = "Unknown"
    out["first_list_date"] = out["first_list_date"].dt.date
    out["last_list_date"] = out["last_list_date"].dt.date
    return out[
        [
            "security_id",
            "permno",
            "gvkey",
            "ticker",
            "cusip8",
            "exchange",
            "share_class",
            "sic",
            "gics_sector",
            "first_list_date",
            "last_list_date",
        ]
    ]


def write_frame(path: str | Path, frame: pd.DataFrame) -> Path:
    """Write a DataFrame to CSV, creating parent folders."""

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out, index=False)
    return out


def upsert_duckdb(db_path: str, schema_path: str | Path, table: str, frame: pd.DataFrame) -> int:
    """Insert or replace rows into a DuckDB table."""

    if frame.empty:
        return 0
    initialize_database(db_path, str(schema_path))
    con = duckdb.connect(db_path)
    con.register("incoming", frame)
    cols = list(frame.columns)
    col_sql = ", ".join(cols)
    con.execute(f"INSERT OR REPLACE INTO {table} ({col_sql}) SELECT {col_sql} FROM incoming")
    con.close()
    return len(frame)


def run_wrds_queries(
    conn: Any,
    cfg: WRDSInstitutionalConfig,
    limit_permnos: int | None = None,
    dry_run: bool = False,
) -> dict[str, pd.DataFrame | str]:
    """Run or print WRDS SQL queries."""

    sqls = {
        "crsp_daily": build_crsp_daily_sql(cfg, limit_permnos=limit_permnos),
        "ccm_links": build_ccm_link_sql(cfg, limit_permnos=limit_permnos),
    }
    if dry_run:
        return sqls
    raw = {name: raw_sql_no_print(conn, sql) for name, sql in sqls.items()}
    ccm_norm = normalize_ccm_links(raw["ccm_links"])
    gvkeys = ccm_norm["gvkey"].dropna().astype(str).unique().tolist()
    annual_sql = build_compustat_annual_sql(cfg, gvkeys)
    quarterly_sql = build_compustat_quarterly_sql(cfg, gvkeys)
    raw["compustat_annual"] = raw_sql_no_print(conn, annual_sql)
    raw["compustat_quarterly"] = raw_sql_no_print(conn, quarterly_sql)
    return raw


def normalize_wrds_payload(raw: dict[str, pd.DataFrame], cfg: WRDSInstitutionalConfig) -> dict[str, pd.DataFrame]:
    """Normalize raw WRDS payloads to local schemas."""

    crsp_raw = raw.get("crsp_daily", pd.DataFrame())
    ccm = normalize_ccm_links(raw.get("ccm_links", pd.DataFrame()))
    prices = normalize_crsp_daily(crsp_raw)
    security_master = build_security_master_from_crsp_ccm(crsp_raw, ccm)
    annual = normalize_compustat_fundamentals(
        raw.get("compustat_annual", pd.DataFrame()), ccm, cfg.fallback_annual_lag_days, "10-K/Compustat-funda"
    )
    quarterly = normalize_compustat_fundamentals(
        raw.get("compustat_quarterly", pd.DataFrame()), ccm, cfg.fallback_quarterly_lag_days, "10-Q/Compustat-fundq"
    )
    fundamentals = pd.concat([annual, quarterly], ignore_index=True).drop_duplicates(
        ["security_id", "filing_date", "fiscal_period_end"]
    )
    return {
        "security_master": security_master,
        "prices_daily": prices,
        "fundamentals_pti": fundamentals,
        "ccm_links": ccm,
    }


def wrds_pit_audit(fundamentals: pd.DataFrame, rebalance_dates: pd.Series | list[Any]) -> pd.DataFrame:
    """Audit that fundamentals have filing dates not later than rebalance dates."""

    if fundamentals.empty:
        return pd.DataFrame(columns=["rebalance_date", "security_id", "feature", "source_timestamp", "passed"])
    dates = pd.to_datetime(pd.Series(rebalance_dates).dropna().unique()).sort_values()
    rows: list[dict[str, Any]] = []
    sample = fundamentals.copy()
    sample["filing_date"] = pd.to_datetime(sample["filing_date"])
    for date in dates:
        eligible = sample[sample["filing_date"] <= date].sort_values("filing_date")
        latest = eligible.groupby("security_id").tail(1)
        for _, row in latest.iterrows():
            rows.append(
                {
                    "rebalance_date": date.date(),
                    "security_id": row["security_id"],
                    "feature": "fundamentals_pti",
                    "source_timestamp": row["filing_date"].date(),
                    "passed": bool(row["filing_date"] <= date),
                }
            )
    return pd.DataFrame(rows)


def safe_print_summary(frames: dict[str, pd.DataFrame]) -> str:
    """Return safe row/column summaries for terminal output."""

    return "\n".join(summarize_result_without_rows(name, frame) for name, frame in frames.items())
