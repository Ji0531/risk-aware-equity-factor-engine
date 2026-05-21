"""Release safety audit for public/demo ZIPs.

This module is intentionally conservative.  It scans repository/package trees for
files or text patterns that should not be included in a public artifact, especially
WRDS credentials and licensed data artifacts.  It reports paths and aggregate
findings only; it never prints WRDS data rows.
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd


@dataclass(frozen=True)
class SafetyAuditConfig:
    root: Path = Path(".")
    output_dir: Path = Path("docs/audit")
    scan_text_files: bool = True
    max_file_bytes_for_text_scan: int = 2_000_000


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except Exception:
        return str(path)


def _iter_files(root: Path) -> Iterable[Path]:
    skip_dirs = {
        ".git",
        ".venv",
        "venv",
        "env",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".ipynb_checkpoints",
    }
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        current = Path(dirpath)
        for name in filenames:
            yield current / name


def _read_text_safely(path: Path, max_bytes: int) -> str | None:
    try:
        if path.stat().st_size > max_bytes:
            return None
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return None


def _finding(
    severity: str,
    category: str,
    finding: str,
    path: str,
    detail: str,
    recommendation: str,
) -> dict[str, str]:
    return {
        "severity": severity,
        "category": category,
        "finding": finding,
        "path": path,
        "detail": detail,
        "recommendation": recommendation,
    }


def _markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "No release-safety findings."
    cols = list(frame.columns)
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in frame.iterrows():
        lines.append("| " + " | ".join(str(row[c]).replace("|", "\\|") for c in cols) + " |")
    return "\n".join(lines)


def _write_outputs(findings: pd.DataFrame, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    findings.to_csv(output_dir / "release_safety_audit.csv", index=False)
    critical = int(findings["severity"].eq("critical").sum()) if not findings.empty else 0
    high = int(findings["severity"].eq("high").sum()) if not findings.empty else 0
    medium = int(findings["severity"].eq("medium").sum()) if not findings.empty else 0
    report = "\n".join(
        [
            "# Release Safety Audit",
            "",
            "This audit is conservative and intended for public/demo release checks.",
            "It reports file paths and diagnostics only; it does not print licensed WRDS rows.",
            "",
            f"Findings: `{len(findings)}` total, `{critical}` critical, `{high}` high, `{medium}` medium.",
            "",
            _markdown_table(findings),
            "",
        ]
    )
    (output_dir / "release_safety_audit.md").write_text(report, encoding="utf-8")


def scan_release_safety(cfg: SafetyAuditConfig) -> pd.DataFrame:
    """Scan a repository/release tree for obvious publication hazards.

    Returns a DataFrame with at least the columns: severity, category, finding,
    path, detail, recommendation.  The output is also written to cfg.output_dir.
    """
    root = cfg.root.resolve()
    rows: list[dict[str, str]] = []

    # Credentials and environment files.
    critical_names = {".env", ".pgpass", "wrds.pgpass"}
    for path in _iter_files(root):
        if path.name in critical_names or path.name.endswith(".env"):
            rows.append(
                _finding(
                    "critical",
                    "secrets",
                    "secret_file_present",
                    _rel(path, root),
                    "Credential/environment file is present in the release tree.",
                    "Remove it from the artifact/repo and rotate credentials if it was shared.",
                )
            )

    # WRDS/licensed data artifacts that should not be in public release packages.
    risky_dirs = [
        root / "data/raw",
        root / "data/interim",
        root / "data/raw/wrds",
        root / "data/interim/wrds",
    ]
    for path in risky_dirs:
        if path.exists():
            rows.append(
                _finding(
                    "high",
                    "licensed_data",
                    "raw_or_interim_data_dir_present",
                    _rel(path, root),
                    "Raw/interim data directories may contain licensed WRDS rows.",
                    "Do not publish raw/interim WRDS data; keep aggregate reports and plots only.",
                )
            )

    risky_exts = {".duckdb", ".parquet", ".feather", ".pkl", ".pickle"}
    for path in _iter_files(root):
        rel = _rel(path, root)
        if path.suffix.lower() in risky_exts:
            severity = "high" if rel.startswith("data/") else "medium"
            rows.append(
                _finding(
                    severity,
                    "licensed_data",
                    "database_or_binary_data_artifact_present",
                    rel,
                    f"File extension {path.suffix} can contain WRDS-derived rows or binary data.",
                    "Exclude from public artifacts unless you have explicit rights to redistribute it.",
                )
            )

    # Repo hygiene hazards.
    for path in _iter_files(root):
        if " 2" in path.name:
            rows.append(
                _finding(
                    "medium",
                    "repo_hygiene",
                    "finder_duplicate_file_present",
                    _rel(path, root),
                    "Filename contains ' 2', usually indicating an accidental Finder duplicate.",
                    "Reconcile or delete duplicate files before publishing.",
                )
            )
        if path.name == ".DS_Store":
            rows.append(
                _finding(
                    "medium",
                    "repo_hygiene",
                    "ds_store_present",
                    _rel(path, root),
                    "macOS metadata file found.",
                    "Delete before publishing.",
                )
            )

    # Text scanning for obvious secret patterns and local absolute paths.
    if cfg.scan_text_files:
        secret_patterns = [
            ("wrds_password", re.compile(r"WRDS_PASSWORD\s*[:=]", re.IGNORECASE)),
            ("generic_password", re.compile(r"\bpassword\s*[:=]\s*[^\s#]+", re.IGNORECASE)),
            ("tiingo_key", re.compile(r"TIINGO_API_KEY\s*[:=]", re.IGNORECASE)),
            ("alpha_vantage_key", re.compile(r"ALPHA_VANTAGE_API_KEY\s*[:=]", re.IGNORECASE)),
            ("fred_key", re.compile(r"FRED_API_KEY\s*[:=]", re.IGNORECASE)),
            ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}", re.IGNORECASE)),
        ]
        local_path_pattern = re.compile(r"/Users/[A-Za-z0-9._-]+/")
        skip_exts = {".pyc", ".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".duckdb", ".parquet"}
        for path in _iter_files(root):
            if path.suffix.lower() in skip_exts:
                continue
            text = _read_text_safely(path, cfg.max_file_bytes_for_text_scan)
            if text is None:
                continue
            rel = _rel(path, root)
            for name, pattern in secret_patterns:
                if pattern.search(text):
                    rows.append(
                        _finding(
                            "critical",
                            "secrets",
                            f"plaintext_secret_pattern_{name}",
                            rel,
                            "A credential-like text pattern was found.",
                            "Inspect manually, remove real secrets, and rotate credentials if exposed.",
                        )
                    )
                    break
            if local_path_pattern.search(text):
                rows.append(
                    _finding(
                        "medium",
                        "repo_hygiene",
                        "local_absolute_path_present",
                        rel,
                        "A /Users/... absolute path was found.",
                        "Replace local absolute paths with project-relative paths.",
                    )
                )

    findings = pd.DataFrame(rows, columns=["severity", "category", "finding", "path", "detail", "recommendation"])
    _write_outputs(findings, cfg.output_dir)
    return findings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scan a release tree for secrets and WRDS publication hazards.")
    parser.add_argument("--root", default=".", help="Repository/release root to scan.")
    parser.add_argument("--output-dir", default="docs/audit", help="Directory for audit CSV/Markdown outputs.")
    parser.add_argument("--no-text-scan", action="store_true", help="Disable text scanning for secret patterns.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    findings = scan_release_safety(
        SafetyAuditConfig(root=Path(args.root), output_dir=Path(args.output_dir), scan_text_files=not args.no_text_scan)
    )
    critical = int(findings["severity"].eq("critical").sum()) if not findings.empty else 0
    high = int(findings["severity"].eq("high").sum()) if not findings.empty else 0
    print("Release safety audit summary")
    print(f"  findings: {len(findings)}")
    print(f"  critical: {critical}")
    print(f"  high: {high}")
    print(f"  output_dir: {args.output_dir}")
    print("  no licensed WRDS rows were printed.")


if __name__ == "__main__":
    main()
