"""CLI for the v1.1.0 WRDS institutional data route."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

from src.data.wrds_connection import (
    create_pgpass_interactively,
    connect_wrds,
    get_wrds_username,
    inspect_pgpass,
    preflight_pgpass_connection,
)
from src.data.wrds_institutional import (
    load_wrds_config,
    normalize_wrds_payload,
    run_wrds_queries,
    safe_print_summary,
    upsert_duckdb,
    write_frame,
    wrds_pit_audit,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run WRDS institutional CRSP/Compustat/CCM pipeline")
    parser.add_argument("--config", default="configs/wrds.yaml")
    parser.add_argument("--db", default=None)
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--username", default=None)
    parser.add_argument("--limit-permnos", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true", help="Print SQL only; do not query or write licensed rows")
    parser.add_argument("--skip-write", action="store_true", help="Run and normalize but do not write to DuckDB")
    parser.add_argument(
        "--connection-test",
        action="store_true",
        help="Validate WRDS username and ~/.pgpass, then run a tiny non-licensed SELECT 1 preflight only.",
    )
    parser.add_argument(
        "--create-pgpass",
        action="store_true",
        help=(
            "Interactively create ~/.pgpass using getpass, then run connection preflight. "
            "Use this instead of a Python here-document; the password is not printed."
        ),
    )
    parser.add_argument(
        "--allow-prompt",
        action="store_true",
        help=(
            "Allow the WRDS package to prompt for credentials. Default is non-interactive to avoid "
            "accidental mistyped usernames. If prompted and the default username is correct, press Enter."
        ),
    )
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--retry-seconds", type=float, default=10.0)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_wrds_config(args.config)
    db_path = args.db or cfg.db_path
    username = get_wrds_username(args.username)

    if args.dry_run:
        sqls = run_wrds_queries(None, cfg, limit_permnos=args.limit_permnos, dry_run=True)
        print("WRDS v1.1.0 dry run. SQL is shown; licensed rows are not queried.")
        for name, sql in sqls.items():
            print(f"\n--- {name} SQL ---")
            print(sql)
        return

    if username:
        status = inspect_pgpass(username)
        print(f"WRDS credential preflight: username={username}; pgpass_exists={status.exists}; pgpass_has_username={status.has_username}")
        print(status.message)

    if args.create_pgpass:
        if not username:
            raise SystemExit("WRDS username is required. Set WRDS_USERNAME or pass --username.")
        status = create_pgpass_interactively(username, overwrite=True, test_connection=True)
        print(f"WRDS .pgpass created at {status.path}; permissions={status.permissions_octal}; username entry present={status.has_username}")
        print("WRDS connection preflight passed; no licensed rows queried.")
        return

    if args.connection_test:
        if not username:
            raise SystemExit("WRDS username is required. Set WRDS_USERNAME or pass --username.")
        preflight_pgpass_connection(username)
        print("WRDS connection preflight passed; no licensed rows queried.")
        return

    conn = connect_wrds(
        username,
        allow_prompt=args.allow_prompt,
        preflight=not args.allow_prompt,
        max_retries=args.max_retries,
        retry_seconds=args.retry_seconds,
    )
    raw = run_wrds_queries(conn, cfg, limit_permnos=args.limit_permnos, dry_run=False)
    raw_frames = {k: v for k, v in raw.items() if isinstance(v, pd.DataFrame)}
    print("WRDS raw extraction summary")
    print(safe_print_summary(raw_frames))

    raw_dir = Path(cfg.raw_dir)
    for name, frame in raw_frames.items():
        write_frame(raw_dir / f"{name}.csv", frame)

    normalized = normalize_wrds_payload(raw_frames, cfg)
    interim_dir = Path(cfg.interim_dir)
    for name, frame in normalized.items():
        write_frame(interim_dir / f"{name}.csv", frame)

    print("\nWRDS normalized summary")
    print(safe_print_summary({k: v for k, v in normalized.items() if k != "ccm_links"}))

    if not args.skip_write:
        counts = {}
        counts["security_master"] = upsert_duckdb(db_path, args.schema, "security_master", normalized["security_master"])
        counts["prices_daily"] = upsert_duckdb(db_path, args.schema, "prices_daily", normalized["prices_daily"])
        counts["fundamentals_pti"] = upsert_duckdb(db_path, args.schema, "fundamentals_pti", normalized["fundamentals_pti"])
        print("\nDuckDB upsert summary")
        for table, n in counts.items():
            print(f"{table}: rows_upserted={n}")

        con = duckdb.connect(db_path)
        dates = con.execute("SELECT DISTINCT signal_date FROM factor_signals_monthly ORDER BY signal_date LIMIT 20").fetchdf()
        if dates.empty:
            dates = con.execute("SELECT DISTINCT trade_date AS signal_date FROM prices_daily ORDER BY trade_date LIMIT 20").fetchdf()
        audit = wrds_pit_audit(normalized["fundamentals_pti"], dates["signal_date"])
        if not audit.empty:
            con.register("wrds_pit_audit", audit)
            con.execute(
                """
                INSERT INTO pit_audit_log (audit_timestamp, rebalance_date, security_id, feature_name,
                                           source_timestamp, passed, detail)
                SELECT CURRENT_TIMESTAMP, rebalance_date, security_id, feature,
                       source_timestamp, passed, 'v1.1.0 WRDS fundamentals PIT audit'
                FROM wrds_pit_audit
                """
            )
        con.close()
        passed = int(audit["passed"].sum()) if not audit.empty else 0
        total = len(audit)
        print(f"WRDS PIT audit passed={passed}/{total}")

    print("\nDo not print or share licensed WRDS rows. Only summaries/counts should be shared.")


if __name__ == "__main__":
    main()
