from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.reporting.release_safety_audit import SafetyAuditConfig, scan_release_safety
from src.reporting.run_manifest import build_manifest
from src.reporting.wrds_integrity import WrdsIntegrityConfig, run_wrds_integrity_checks


def test_wrds_integrity_checks_with_small_duckdb(tmp_path: Path) -> None:
    db = tmp_path / "research.duckdb"
    con = duckdb.connect(str(db))
    con.execute("CREATE TABLE security_master(security_id VARCHAR)")
    con.execute("INSERT INTO security_master VALUES ('CRSP:1'), ('CRSP:2')")
    con.execute("CREATE TABLE prices_daily(security_id VARCHAR, trade_date DATE)")
    con.execute("INSERT INTO prices_daily VALUES ('CRSP:1', DATE '2020-01-01'), ('CRSP:2', DATE '2020-01-01')")
    con.execute("CREATE TABLE fundamentals_pti(security_id VARCHAR, fiscal_period_end DATE, filing_date DATE)")
    con.execute("INSERT INTO fundamentals_pti VALUES ('CRSP:1', DATE '2019-12-31', DATE '2020-02-15')")
    con.execute("CREATE TABLE factor_signals_monthly(security_id VARCHAR)")
    con.execute("INSERT INTO factor_signals_monthly VALUES ('CRSP:1'), ('CRSP:2')")
    con.execute("CREATE TABLE pit_audit_log(passed BOOLEAN)")
    con.execute("INSERT INTO pit_audit_log VALUES (true)")
    con.close()

    portfolio_dir = tmp_path / "portfolio"
    signal_dir = tmp_path / "signals"
    portfolio_dir.mkdir()
    signal_dir.mkdir()
    pd.DataFrame({"x": [1]}).to_csv(signal_dir / "wrds_factor_signals_monthly.csv", index=False)
    pd.DataFrame({"signal": ["lowvol_z"], "rank_ic_mean": [0.1]}).to_csv(signal_dir / "signal_ic_summary.csv", index=False)
    pd.DataFrame({"strategy": ["s"], "var_95": [0.01], "es_95": [0.02]}).to_csv(portfolio_dir / "wrds_portfolio_metrics.csv", index=False)
    pd.DataFrame({"trade_date": ["2020-01-01"], "daily_return": [0.01]}).to_csv(portfolio_dir / "wrds_portfolio_daily_returns.csv", index=False)
    pd.DataFrame({"trade_date": ["2020-01-01"], "wealth": [1.01]}).to_csv(portfolio_dir / "wrds_portfolio_cumulative_wealth.csv", index=False)
    pd.DataFrame({"strategy": ["s"], "one_way_turnover": [0.1]}).to_csv(portfolio_dir / "wrds_portfolio_rebalance_diagnostics.csv", index=False)
    pd.DataFrame({"gate": ["g"], "passed": [True], "detail": ["ok"]}).to_csv(portfolio_dir / "wrds_portfolio_acceptance_summary.csv", index=False)
    (portfolio_dir / "wrds_portfolio_risk_report.md").write_text("not live-trading", encoding="utf-8")

    cfg = WrdsIntegrityConfig(
        db_path=db,
        wrds_portfolio_dir=portfolio_dir,
        wrds_signal_dir=signal_dir,
        output_dir=tmp_path / "integrity",
        min_price_rows=2,
        min_signal_rows=2,
        min_security_rows=2,
    )
    result = run_wrds_integrity_checks(cfg)
    assert Path(result["summary_path"]).exists()
    assert int(result["checks_passed"]) >= 10


def test_manifest_and_release_safety_audit(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "configs").mkdir()
    (root / "configs" / "wrds.yaml").write_text("paths: {}\n", encoding="utf-8")
    out = root / "data/processed/wrds_manifest/run_manifest.json"
    manifest = build_manifest(root, out, run_id="test_run")
    assert out.exists()
    assert manifest["run_id"] == "test_run"
    assert manifest["privacy"]["wrds_raw_rows_included"] is False

    (root / ".env").write_text("WRDS_PASSWORD=abc1234567890\n", encoding="utf-8")
    findings = scan_release_safety(SafetyAuditConfig(root=root, output_dir=root / "audit"))
    assert not findings.empty
    assert findings["severity"].eq("critical").any()
