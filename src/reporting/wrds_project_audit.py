"""Project safety, reproducibility, and WRDS artifact audit helpers.

This module checks repository hygiene and aggregate artifact integrity.  It does
not print or redistribute raw WRDS rows.  Any database checks return counts only.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
import json
import os
import platform
import re
import subprocess
import sys

import pandas as pd

try:  # DuckDB is optional for repository-only audits.
    import duckdb  # type: ignore
except Exception:  # pragma: no cover
    duckdb = None  # type: ignore


PASS = "PASS"
WARN = "WARN"
FAIL = "FAIL"


@dataclass(frozen=True)
class AuditConfig:
    project_root: Path = Path(".")
    db_path: Path | None = None
    portfolio_dir: Path = Path("data/processed/wrds_portfolio_risk")
    signal_dir: Path = Path("data/processed/signals_wrds_full")
    output_dir: Path = Path("docs/audit")
    scan_text_files: bool = True
    max_file_bytes_for_text_scan: int = 2_000_000


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)


def _row(section: str, check: str, status: str, detail: str, recommendation: str = "") -> dict[str, str]:
    return {
        "section": section,
        "check": check,
        "status": status,
        "detail": detail,
        "recommendation": recommendation,
    }


def _iter_files(root: Path) -> Iterable[Path]:
    skip_dirs = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for name in filenames:
            yield current / name


def _read_text_safely(path: Path, max_bytes: int) -> str | None:
    try:
        if path.stat().st_size > max_bytes:
            return None
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None


def _git_commit(root: Path) -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, stderr=subprocess.DEVNULL)
        return out.decode("utf-8").strip()
    except Exception:
        return "unknown"


def _module_version(name: str) -> str:
    try:
        module = __import__(name)
        return str(getattr(module, "__version__", "unknown"))
    except Exception:
        return "not_installed"


def check_security_and_license(cfg: AuditConfig) -> list[dict[str, str]]:
    root = cfg.project_root
    rows: list[dict[str, str]] = []

    forbidden_names = [".env", ".pgpass"]
    found_forbidden = [p for p in _iter_files(root) if p.name in forbidden_names]
    rows.append(
        _row(
            "security",
            "no_secrets_files_committed",
            PASS if not found_forbidden else FAIL,
            "no .env/.pgpass found" if not found_forbidden else ", ".join(_rel(p, root) for p in found_forbidden[:20]),
            "Remove secret files from the repo/archive. Rotate exposed credentials if they were shared.",
        )
    )

    raw_wrds_candidates = [
        root / "data/raw/wrds",
        root / "data/raw/wrds_smoke",
        root / "data/interim/wrds",
        root / "data/interim/wrds_smoke",
    ]
    existing_raw = [p for p in raw_wrds_candidates if p.exists()]
    rows.append(
        _row(
            "security",
            "raw_wrds_dirs_not_present_in_release",
            PASS if not existing_raw else WARN,
            "no WRDS raw/interim dirs found" if not existing_raw else ", ".join(_rel(p, root) for p in existing_raw),
            "Do not publish raw/interim WRDS data. Keep aggregate reports/plots only.",
        )
    )

    risky_exts = {".duckdb", ".parquet", ".feather"}
    risky_files = [p for p in _iter_files(root) if p.suffix.lower() in risky_exts and "data/processed" in _rel(p, root)]
    rows.append(
        _row(
            "security",
            "processed_db_files_not_in_public_release",
            PASS if not risky_files else WARN,
            "no processed DB/parquet artifacts found" if not risky_files else ", ".join(_rel(p, root) for p in risky_files[:20]),
            "For public release, include aggregate CSV/PNG/MD only unless your license permits sharing the file.",
        )
    )

    if cfg.scan_text_files:
        secret_patterns = [
            re.compile(r"WRDS_PASSWORD\s*=", re.IGNORECASE),
            re.compile(r"TIINGO_API_KEY\s*=", re.IGNORECASE),
            re.compile(r"ALPHA_VANTAGE_API_KEY\s*=", re.IGNORECASE),
            re.compile(r"FRED_API_KEY\s*=", re.IGNORECASE),
            re.compile(r"password\s*[:=]\s*[^\s#]+", re.IGNORECASE),
        ]
        hits: list[str] = []
        for p in _iter_files(root):
            if p.suffix.lower() in {".pyc", ".png", ".jpg", ".jpeg", ".pdf", ".duckdb", ".zip"}:
                continue
            text = _read_text_safely(p, cfg.max_file_bytes_for_text_scan)
            if not text:
                continue
            if any(pattern.search(text) for pattern in secret_patterns):
                hits.append(_rel(p, root))
        rows.append(
            _row(
                "security",
                "no_plaintext_secret_patterns",
                PASS if not hits else WARN,
                "no obvious secret patterns found" if not hits else ", ".join(hits[:30]),
                "Inspect flagged files manually; false positives are possible, but real keys/passwords must be removed.",
            )
        )

    return rows


def check_repo_hygiene(cfg: AuditConfig) -> list[dict[str, str]]:
    root = cfg.project_root
    rows: list[dict[str, str]] = []

    duplicate_2 = [p for p in _iter_files(root) if " 2" in p.name]
    rows.append(
        _row(
            "repo_hygiene",
            "no_macos_duplicate_2_files",
            PASS if not duplicate_2 else WARN,
            "no duplicate ' 2' files found" if not duplicate_2 else ", ".join(_rel(p, root) for p in duplicate_2[:40]),
            "Remove or reconcile Finder duplicate files before publishing.",
        )
    )

    cache_dirs = [p for p in root.rglob("*") if p.is_dir() and p.name in {"__pycache__", ".pytest_cache", "__MACOSX"}]
    rows.append(
        _row(
            "repo_hygiene",
            "no_cache_dirs",
            PASS if not cache_dirs else WARN,
            "no cache dirs found" if not cache_dirs else ", ".join(_rel(p, root) for p in cache_dirs[:40]),
            "Delete cache folders before creating public/demo ZIPs.",
        )
    )

    ds_store = [p for p in _iter_files(root) if p.name == ".DS_Store"]
    rows.append(
        _row(
            "repo_hygiene",
            "no_ds_store_files",
            PASS if not ds_store else WARN,
            "no .DS_Store files found" if not ds_store else ", ".join(_rel(p, root) for p in ds_store[:40]),
            "Delete .DS_Store files before publishing.",
        )
    )

    local_path_hits: list[str] = []
    pattern = re.compile(r"/Users/[A-Za-z0-9._-]+/")
    if cfg.scan_text_files:
        for p in _iter_files(root):
            if p.suffix.lower() in {".pyc", ".png", ".jpg", ".jpeg", ".pdf", ".duckdb", ".zip"}:
                continue
            text = _read_text_safely(p, cfg.max_file_bytes_for_text_scan)
            if text and pattern.search(text):
                local_path_hits.append(_rel(p, root))
    rows.append(
        _row(
            "repo_hygiene",
            "no_local_absolute_paths",
            PASS if not local_path_hits else WARN,
            "no /Users/... absolute paths found" if not local_path_hits else ", ".join(local_path_hits[:40]),
            "Replace local absolute paths with project-relative paths.",
        )
    )

    gitignore = root / ".gitignore"
    gitignore_text = gitignore.read_text(encoding="utf-8", errors="ignore") if gitignore.exists() else ""
    required_tokens = [".env", "*.duckdb", "data/raw", "data/interim", "data/processed"]
    missing_tokens = [t for t in required_tokens if t not in gitignore_text]
    rows.append(
        _row(
            "repo_hygiene",
            "gitignore_protects_data_and_secrets",
            PASS if not missing_tokens else WARN,
            "required tokens present" if not missing_tokens else f"missing: {missing_tokens}",
            "Update .gitignore to exclude secrets, WRDS data, DuckDB files, and caches.",
        )
    )

    return rows


def check_reproducibility(cfg: AuditConfig) -> list[dict[str, str]]:
    root = cfg.project_root
    rows: list[dict[str, str]] = []

    req = root / "requirements.txt"
    req_text = req.read_text(encoding="utf-8", errors="ignore") if req.exists() else ""
    pandas_pinned = bool(re.search(r"pandas\s*>=\s*2\.2(?:\.0)?\s*,\s*<\s*2\.3", req_text))
    rows.append(
        _row(
            "reproducibility",
            "pandas_version_compatible_with_wrds",
            PASS if pandas_pinned else WARN,
            "pandas pinned to >=2.2,<2.3" if pandas_pinned else "requirements.txt does not pin pandas <2.3",
            "Use pandas>=2.2.0,<2.3 because wrds currently requires pandas<2.3.",
        )
    )

    rows.append(_row("reproducibility", "python_version", PASS, platform.python_version(), ""))
    rows.append(_row("reproducibility", "git_commit", PASS, _git_commit(root), ""))
    for name in ["pandas", "duckdb", "numpy", "matplotlib", "plotly", "streamlit", "wrds"]:
        rows.append(_row("reproducibility", f"{name}_version", PASS, _module_version(name), ""))
    return rows


def check_artifacts(cfg: AuditConfig) -> list[dict[str, str]]:
    root = cfg.project_root
    rows: list[dict[str, str]] = []
    portfolio_dir = root / cfg.portfolio_dir
    signal_dir = root / cfg.signal_dir

    required_portfolio = [
        "wrds_portfolio_metrics.csv",
        "wrds_portfolio_daily_returns.csv",
        "wrds_portfolio_cumulative_wealth.csv",
        "wrds_portfolio_rebalance_diagnostics.csv",
        "wrds_portfolio_acceptance_summary.csv",
        "public_vs_wrds_portfolio_comparison.csv",
        "wrds_portfolio_risk_report.md",
    ]
    missing = [name for name in required_portfolio if not (portfolio_dir / name).exists() or (portfolio_dir / name).stat().st_size == 0]
    rows.append(
        _row(
            "artifacts",
            "required_wrds_portfolio_outputs_exist",
            PASS if not missing else FAIL,
            "all required WRDS portfolio outputs present" if not missing else f"missing/empty: {missing}",
            "Run python -m src.backtest.run_wrds_portfolio_risk --config configs/wrds_portfolio_risk.yaml",
        )
    )

    required_signal = ["signal_ic_summary.csv", "wrds_value_quality_coverage.csv", "wrds_factor_signals_monthly.csv"]
    missing_signal = [name for name in required_signal if not (signal_dir / name).exists() or (signal_dir / name).stat().st_size == 0]
    rows.append(
        _row(
            "artifacts",
            "required_wrds_signal_outputs_exist",
            PASS if not missing_signal else WARN,
            "all key WRDS signal outputs present" if not missing_signal else f"missing/empty: {missing_signal}",
            "Run python -m src.signals.run_wrds_value_quality_signals before signal visualizations.",
        )
    )

    acc_path = portfolio_dir / "wrds_portfolio_acceptance_summary.csv"
    if acc_path.exists():
        acc = pd.read_csv(acc_path)
        if "passed" in acc.columns:
            passed = acc["passed"].astype(str).str.lower().isin(["true", "1", "yes"]).sum()
            status = PASS if passed == len(acc) else FAIL
            detail = f"passed={passed}/{len(acc)}"
        else:
            status = FAIL
            detail = "missing passed column"
    else:
        status = FAIL
        detail = "acceptance file missing"
    rows.append(
        _row(
            "artifacts",
            "wrds_portfolio_acceptance_all_passed",
            status,
            detail,
            "Fix failed acceptance gates before publishing results.",
        )
    )
    return rows


def _db_scalar(con: Any, sql: str) -> Any:
    return con.execute(sql).fetchone()[0]


def check_database_integrity(cfg: AuditConfig) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    if cfg.db_path is None:
        rows.append(_row("database", "db_integrity_skipped", WARN, "no --db path supplied", "Pass --db data/processed/research.duckdb to enable count-only DB checks."))
        return rows
    db_path = cfg.project_root / cfg.db_path
    if not db_path.exists():
        rows.append(_row("database", "db_exists", FAIL, f"not found: {cfg.db_path}", "Run the WRDS data pipeline or pass the correct --db path."))
        return rows
    if duckdb is None:
        rows.append(_row("database", "duckdb_available", FAIL, "duckdb module not importable", "Install project requirements."))
        return rows

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        checks = {
            "security_master_crsp_rows": "SELECT COUNT(*) FROM security_master WHERE security_id LIKE 'CRSP:%'",
            "prices_daily_crsp_rows": "SELECT COUNT(*) FROM prices_daily WHERE security_id LIKE 'CRSP:%'",
            "fundamentals_pti_crsp_rows": "SELECT COUNT(*) FROM fundamentals_pti WHERE security_id LIKE 'CRSP:%'",
            "factor_signals_crsp_rows": "SELECT COUNT(*) FROM factor_signals_monthly WHERE security_id LIKE 'CRSP:%'",
            "pit_audit_failed_rows": "SELECT COUNT(*) FROM pit_audit_log WHERE passed = false",
            "prices_duplicate_groups": """
                SELECT COUNT(*) FROM (
                    SELECT security_id, trade_date, COUNT(*) AS n
                    FROM prices_daily
                    GROUP BY 1,2 HAVING COUNT(*) > 1
                )
            """,
            "fundamentals_duplicate_groups": """
                SELECT COUNT(*) FROM (
                    SELECT security_id, fiscal_period_end, filing_date, COUNT(*) AS n
                    FROM fundamentals_pti
                    GROUP BY 1,2,3 HAVING COUNT(*) > 1
                )
            """,
        }
        values = {name: int(_db_scalar(con, sql)) for name, sql in checks.items()}
    finally:
        con.close()

    positive_required = ["security_master_crsp_rows", "prices_daily_crsp_rows", "fundamentals_pti_crsp_rows", "factor_signals_crsp_rows"]
    for name in positive_required:
        rows.append(_row("database", name, PASS if values[name] > 0 else FAIL, f"count={values[name]}", "Counts only; raw licensed rows are not printed."))
    rows.append(_row("database", "pit_audit_failed_rows_zero", PASS if values["pit_audit_failed_rows"] == 0 else FAIL, f"count={values['pit_audit_failed_rows']}", "Investigate PIT alignment before interpreting signals."))
    rows.append(_row("database", "prices_duplicate_groups_zero", PASS if values["prices_duplicate_groups"] == 0 else WARN, f"count={values['prices_duplicate_groups']}", "Duplicate security/date rows can distort backtests."))
    rows.append(_row("database", "fundamentals_duplicate_groups_zero", PASS if values["fundamentals_duplicate_groups"] == 0 else WARN, f"count={values['fundamentals_duplicate_groups']}", "Duplicate security/fiscal/filing rows can distort value/quality signals."))
    return rows


def run_audit(cfg: AuditConfig) -> tuple[pd.DataFrame, Path, Path]:
    root = cfg.project_root.resolve()
    out_dir = (root / cfg.output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, str]] = []
    rows.extend(check_security_and_license(cfg))
    rows.extend(check_repo_hygiene(cfg))
    rows.extend(check_reproducibility(cfg))
    rows.extend(check_artifacts(cfg))
    rows.extend(check_database_integrity(cfg))

    frame = pd.DataFrame(rows)
    csv_path = out_dir / "wrds_project_audit_summary.csv"
    md_path = out_dir / "wrds_project_audit_report.md"
    manifest_path = out_dir / "run_manifest.json"
    frame.to_csv(csv_path, index=False)

    status_counts = frame["status"].value_counts().to_dict() if not frame.empty else {}
    manifest = {
        "project_root": str(root),
        "python_version": platform.python_version(),
        "git_commit": _git_commit(root),
        "status_counts": status_counts,
        "portfolio_dir": str(cfg.portfolio_dir),
        "signal_dir": str(cfg.signal_dir),
        "db_path": str(cfg.db_path) if cfg.db_path else None,
        "package_versions": {name: _module_version(name) for name in ["pandas", "duckdb", "numpy", "matplotlib", "plotly", "streamlit", "wrds"]},
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    def status_icon(status: str) -> str:
        return {PASS: "✅", WARN: "⚠️", FAIL: "❌"}.get(status, "")

    lines = [
        "# WRDS Project Audit Report",
        "",
        "This report checks repository hygiene, WRDS license safety, reproducibility, aggregate artifact presence, and count-only database integrity.",
        "It does not print or redistribute raw WRDS licensed rows.",
        "",
        "## Status summary",
        "",
        "| Status | Count |",
        "|---|---:|",
    ]
    for status in [FAIL, WARN, PASS]:
        lines.append(f"| {status_icon(status)} {status} | {int(status_counts.get(status, 0))} |")
    lines.extend(["", "## Checks", "", "| Section | Check | Status | Detail | Recommendation |", "|---|---|---|---|---|"])
    for _, row in frame.iterrows():
        lines.append(
            f"| {row['section']} | {row['check']} | {status_icon(row['status'])} {row['status']} | {str(row['detail']).replace('|','/')} | {str(row['recommendation']).replace('|','/')} |"
        )
    lines.extend(["", "## Run manifest", "", f"- Manifest: `{manifest_path.relative_to(root)}`", f"- CSV: `{csv_path.relative_to(root)}`"])
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return frame, csv_path, md_path
