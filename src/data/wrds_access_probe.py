"""WRDS entitlement probe for CRSP, Compustat, CCM, and WRDS Cloud planning.

This script checks *access status*, not licensed research data. Do not paste WRDS
passwords into ChatGPT. Do not share licensed data rows. Sharing this script's
summary table is safe because it reports only PASS/FAIL metadata.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, asdict
from typing import Any, Iterable

from src.data.config import load_project_env


REQUIRED_LIBRARY_PATTERNS = {
    "crsp": ("crsp",),
    "compustat": ("comp",),
    "ccm": ("ccm",),
}

SQL_PROBES = {
    "crsp_daily_stock_dsf": "SELECT permno, date, prc, ret, shrout FROM crsp.dsf LIMIT 1",
    "crsp_monthly_stock_msf": "SELECT permno, date, prc, ret, shrout FROM crsp.msf LIMIT 1",
    "compustat_annual_funda": "SELECT gvkey, datadate, fyear, at, ceq, ni FROM comp.funda LIMIT 1",
    "compustat_quarterly_fundq": "SELECT gvkey, datadate, fyearq, fqtr, atq, ceqq, niq FROM comp.fundq LIMIT 1",
    "ccm_link_history_lnkhist": "SELECT gvkey, lpermno, linkdt, linkenddt, linktype, linkprim FROM crsp.ccmxpf_lnkhist LIMIT 1",
    "ccm_legacy_linktable": "SELECT gvkey, lpermno, linkdt, linkenddt, linktype, linkprim FROM crsp.ccmxpf_linktable LIMIT 1",
}


@dataclass(frozen=True)
class ProbeStatus:
    name: str
    passed: bool
    detail: str


def classify_libraries(libraries: Iterable[str]) -> dict[str, ProbeStatus]:
    libs = sorted({str(x).lower() for x in libraries})
    result: dict[str, ProbeStatus] = {}
    for name, patterns in REQUIRED_LIBRARY_PATTERNS.items():
        matches = [lib for lib in libs if any(pattern in lib for pattern in patterns)]
        result[name] = ProbeStatus(
            name=name,
            passed=bool(matches),
            detail=", ".join(matches[:20]) if matches else "no matching library visible",
        )
    return result


def run_sql_probes(conn: Any, *, skip_legacy_ccm: bool = False) -> dict[str, ProbeStatus]:
    results: dict[str, ProbeStatus] = {}
    for name, sql in SQL_PROBES.items():
        if skip_legacy_ccm and name == "ccm_legacy_linktable":
            continue
        try:
            # We intentionally do not print the returned row because WRDS data is licensed.
            conn.raw_sql(sql)
            results[name] = ProbeStatus(name=name, passed=True, detail="query succeeded; licensed rows not printed")
        except Exception as exc:  # noqa: BLE001 - we want a diagnostic summary for many backend errors.
            results[name] = ProbeStatus(name=name, passed=False, detail=f"{type(exc).__name__}: {str(exc)[:240]}")
    return results


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Check WRDS access for CRSP, Compustat, CCM, and query route readiness.")
    parser.add_argument("--username", default=os.getenv("WRDS_USERNAME"), help="WRDS username. Password is handled by WRDS/wrds package prompt or .pgpass.")
    parser.add_argument("--list-only", action="store_true", help="Only list visible libraries; do not run SQL probes.")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON summary.")
    args = parser.parse_args()

    try:
        import wrds  # type: ignore
    except ModuleNotFoundError as exc:
        raise SystemExit("Install optional WRDS dependency first: pip install -r requirements-wrds.txt") from exc

    if args.username:
        conn = wrds.Connection(wrds_username=args.username)
    else:
        conn = wrds.Connection()

    try:
        libraries = sorted(conn.list_libraries())
        library_status = classify_libraries(libraries)
        sql_status = {} if args.list_only else run_sql_probes(conn)
    finally:
        conn.close()

    payload = {
        "visible_library_count": len(libraries),
        "library_status": {k: asdict(v) for k, v in library_status.items()},
        "sql_status": {k: asdict(v) for k, v in sql_status.items()},
        "do_not_share": "Do not share WRDS password or licensed data rows. This output intentionally reports only metadata.",
    }

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
        return

    print("WRDS access probe summary")
    print(f"visible_library_count={len(libraries)}")
    print("\nlibrary checks")
    for status in library_status.values():
        print(f"  {status.name}: {'PASS' if status.passed else 'FAIL'} — {status.detail}")
    if sql_status:
        print("\nSQL probes")
        for status in sql_status.values():
            print(f"  {status.name}: {'PASS' if status.passed else 'FAIL'} — {status.detail}")
    print("\nOnly send me this summary/status output. Do not send password or licensed data rows.")


if __name__ == "__main__":
    main()
