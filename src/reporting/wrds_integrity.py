"""Aggregate-only WRDS integrity checks.

The checks in this module report counts, duplicate-key diagnostics, acceptance
summary status, and artifact existence. They never print licensed WRDS rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

try:
    import duckdb  # type: ignore
except Exception:  # pragma: no cover - allows artifact-only checks in minimal envs
    duckdb = None  # type: ignore


@dataclass(frozen=True)
class WrdsIntegrityConfig:
    db_path: Path = Path("data/processed/research.duckdb")
    wrds_portfolio_dir: Path = Path("data/processed/wrds_portfolio_risk")
    wrds_signal_dir: Path = Path("data/processed/signals_wrds_full")
    output_dir: Path = Path("data/processed/wrds_integrity")
    min_price_rows: int = 100_000
    min_signal_rows: int = 100_000
    min_security_rows: int = 100
    require_pit_audit: bool = True


def load_config(path: Path | str | None) -> WrdsIntegrityConfig:
    if path is None:
        return WrdsIntegrityConfig()
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Integrity config not found: {cfg_path}")
    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    paths = raw.get("paths", {}) or {}
    acceptance = raw.get("acceptance", {}) or {}
    return WrdsIntegrityConfig(
        db_path=Path(paths.get("db_path", "data/processed/research.duckdb")),
        wrds_portfolio_dir=Path(paths.get("wrds_portfolio_dir", "data/processed/wrds_portfolio_risk")),
        wrds_signal_dir=Path(paths.get("wrds_signal_dir", "data/processed/signals_wrds_full")),
        output_dir=Path(paths.get("output_dir", "data/processed/wrds_integrity")),
        min_price_rows=int(acceptance.get("min_price_rows", 100_000)),
        min_signal_rows=int(acceptance.get("min_signal_rows", 100_000)),
        min_security_rows=int(acceptance.get("min_security_rows", 100)),
        require_pit_audit=bool(acceptance.get("require_pit_audit", True)),
    )


def _bool_series(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1", "yes", "y", "pass", "passed"])


def _add(rows: list[dict[str, Any]], gate: str, passed: bool, detail: str, value: Any = None) -> None:
    rows.append({"gate": gate, "passed": bool(passed), "value": value, "detail": detail})


def _table_exists(con: Any, table_name: str) -> bool:
    try:
        found = con.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = ?", [table_name]
        ).fetchone()[0]
        return int(found) > 0
    except Exception:
        try:
            names = {str(row[0]) for row in con.execute("SHOW TABLES").fetchall()}
            return table_name in names
        except Exception:
            return False


def _scalar(con: Any, sql: str) -> int | float | None:
    try:
        value = con.execute(sql).fetchone()[0]
        if value is None:
            return None
        if isinstance(value, bool):
            return int(value)
        return value
    except Exception:
        return None


def run_db_checks(cfg: WrdsIntegrityConfig) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not cfg.db_path.exists():
        _add(rows, "db_exists", False, f"Missing DB: {cfg.db_path}", 0)
        return rows
    _add(rows, "db_exists", True, f"DB found: {cfg.db_path}", cfg.db_path.stat().st_size)
    if duckdb is None:
        _add(rows, "duckdb_import_available", False, "duckdb is not installed; skipping database table checks", 0)
        return rows
    con = duckdb.connect(str(cfg.db_path), read_only=True)
    try:
        for table in ["security_master", "prices_daily", "fundamentals_pti", "factor_signals_monthly", "pit_audit_log"]:
            exists = _table_exists(con, table)
            _add(rows, f"table_exists_{table}", exists, table, int(exists))

        if _table_exists(con, "security_master"):
            n = _scalar(con, "SELECT COUNT(*) FROM security_master WHERE security_id LIKE 'CRSP:%'")
            _add(rows, "security_master_crsp_rows", (n or 0) >= cfg.min_security_rows, f"min={cfg.min_security_rows}", n)

        if _table_exists(con, "prices_daily"):
            n = _scalar(con, "SELECT COUNT(*) FROM prices_daily WHERE security_id LIKE 'CRSP:%'")
            _add(rows, "prices_daily_crsp_rows", (n or 0) >= cfg.min_price_rows, f"min={cfg.min_price_rows}", n)
            dup = _scalar(
                con,
                """
                SELECT COUNT(*)
                FROM (
                    SELECT security_id, trade_date, COUNT(*) AS n
                    FROM prices_daily
                    WHERE security_id LIKE 'CRSP:%'
                    GROUP BY 1, 2
                    HAVING COUNT(*) > 1
                )
                """,
            )
            _add(rows, "prices_daily_duplicate_security_date", (dup or 0) == 0, "duplicate groups should be 0", dup)

        if _table_exists(con, "fundamentals_pti"):
            n = _scalar(con, "SELECT COUNT(*) FROM fundamentals_pti WHERE security_id LIKE 'CRSP:%'")
            _add(rows, "fundamentals_pti_crsp_rows", (n or 0) > 0, "must be non-empty", n)
            dup = _scalar(
                con,
                """
                SELECT COUNT(*)
                FROM (
                    SELECT security_id, fiscal_period_end, filing_date, COUNT(*) AS n
                    FROM fundamentals_pti
                    WHERE security_id LIKE 'CRSP:%'
                    GROUP BY 1, 2, 3
                    HAVING COUNT(*) > 1
                )
                """,
            )
            _add(rows, "fundamentals_pti_duplicate_period_filing", (dup or 0) == 0, "duplicate groups should be 0", dup)

        if _table_exists(con, "factor_signals_monthly"):
            n = _scalar(con, "SELECT COUNT(*) FROM factor_signals_monthly WHERE security_id LIKE 'CRSP:%'")
            _add(rows, "factor_signals_monthly_crsp_rows", (n or 0) >= cfg.min_signal_rows, f"min={cfg.min_signal_rows}", n)

        if _table_exists(con, "pit_audit_log"):
            n = _scalar(con, "SELECT COUNT(*) FROM pit_audit_log")
            failed = _scalar(con, "SELECT COUNT(*) FROM pit_audit_log WHERE passed = false")
            _add(rows, "pit_audit_rows", (n or 0) > 0 if cfg.require_pit_audit else True, "must be non-empty when required", n)
            _add(rows, "pit_audit_failed_rows", (failed or 0) == 0, "failed PIT rows should be 0", failed)
    finally:
        con.close()
    return rows


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    return pd.read_csv(path)


def run_artifact_checks(cfg: WrdsIntegrityConfig) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    required_files = [
        cfg.wrds_signal_dir / "wrds_factor_signals_monthly.csv",
        cfg.wrds_signal_dir / "signal_ic_summary.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_metrics.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_daily_returns.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_cumulative_wealth.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_rebalance_diagnostics.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_acceptance_summary.csv",
        cfg.wrds_portfolio_dir / "wrds_portfolio_risk_report.md",
    ]
    for path in required_files:
        ok = path.exists() and path.stat().st_size > 0
        _add(rows, f"artifact_exists_{path.name}", ok, str(path), path.stat().st_size if path.exists() else 0)

    acc = _read_csv(cfg.wrds_portfolio_dir / "wrds_portfolio_acceptance_summary.csv")
    if acc.empty or "passed" not in acc.columns:
        _add(rows, "portfolio_acceptance_all_passed", False, "missing or invalid acceptance summary", 0)
    else:
        passed = bool(_bool_series(acc["passed"]).all())
        _add(rows, "portfolio_acceptance_all_passed", passed, f"passed={_bool_series(acc['passed']).sum()}/{len(acc)}", int(passed))

    metrics = _read_csv(cfg.wrds_portfolio_dir / "wrds_portfolio_metrics.csv")
    tail_cols = {"var_95", "es_95"}
    tail_ok = not metrics.empty and tail_cols.issubset(metrics.columns) and metrics[list(tail_cols)].notna().any().all()
    _add(rows, "tail_risk_columns_present", bool(tail_ok), "requires var_95 and es_95", int(bool(tail_ok)))
    return rows


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "No checks available."
    cols = list(frame.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join(str(row[c]).replace("|", "\\|") for c in cols) + " |")
    return "\n".join(lines)


def build_integrity_report(summary: pd.DataFrame) -> str:
    passed = int(summary["passed"].astype(bool).sum()) if "passed" in summary.columns else 0
    total = int(len(summary))
    lines = [
        "# WRDS Integrity Check Report",
        "",
        "This report uses only aggregate counts and diagnostics. It does not print licensed WRDS rows.",
        "",
        f"Overall checks passed: `{passed}/{total}`.",
        "",
        _markdown_table(summary),
        "",
    ]
    return "\n".join(lines)


def run_wrds_integrity_checks(cfg: WrdsIntegrityConfig) -> dict[str, str | int]:
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    rows = run_db_checks(cfg) + run_artifact_checks(cfg)
    summary = pd.DataFrame(rows)
    summary_path = cfg.output_dir / "wrds_integrity_summary.csv"
    report_path = cfg.output_dir / "wrds_integrity_report.md"
    summary.to_csv(summary_path, index=False)
    report_path.write_text(build_integrity_report(summary), encoding="utf-8")
    return {
        "summary_path": str(summary_path),
        "report_path": str(report_path),
        "checks_total": int(len(summary)),
        "checks_passed": int(summary["passed"].astype(bool).sum()) if not summary.empty else 0,
        "licensed_wrds_rows_used": 0,
    }
