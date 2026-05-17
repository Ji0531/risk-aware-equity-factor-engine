"""Public-route daily price ingestion for Tiingo, Alpha Vantage, and yfinance.

This module writes three layers:
1. raw vendor payloads under data/raw/prices/<vendor>/
2. normalized interim CSV under data/interim/prices/
3. canonical DuckDB table prices_daily

The public-only route is suitable for validating the engine, not for survivorship-free claims.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
import requests

from src.data.config import DEFAULT_UNIVERSE_CONFIG, load_mvp_tickers, load_project_env
from src.data.database import connect, initialize_database
from src.data.universe_builder import make_security_id, upsert_security_master, build_public_security_master

TIINGO_URL = "https://api.tiingo.com/tiingo/daily/{ticker}/prices"
ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"


@dataclass(frozen=True)
class PriceIngestionResult:
    vendor: str
    tickers_requested: int
    rows_normalized: int
    rows_written: int
    raw_dir: Path
    interim_path: Path
    errors: tuple[str, ...] = ()


class VendorRateLimitError(RuntimeError):
    """Raised when a vendor keeps returning HTTP 429 after retries."""


class VendorAPIError(RuntimeError):
    """Raised for non-rate-limit vendor API failures."""


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ensure_dirs(vendor: str) -> tuple[Path, Path]:
    raw_dir = Path("data/raw/prices") / vendor
    interim_dir = Path("data/interim/prices")
    raw_dir.mkdir(parents=True, exist_ok=True)
    interim_dir.mkdir(parents=True, exist_ok=True)
    return raw_dir, interim_dir


def _retry_sleep_seconds(response: requests.Response, attempt: int, base_backoff_seconds: float) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after:
        try:
            return max(float(retry_after), 0.0)
        except ValueError:
            pass
    # Exponential backoff with small jitter. The cap prevents accidental overnight sleeps.
    return min(base_backoff_seconds * (2 ** attempt) + random.uniform(0.0, 1.0), 300.0)


def _request_json(
    url: str,
    params: dict[str, Any],
    headers: dict[str, str] | None = None,
    *,
    max_retries: int = 5,
    base_backoff_seconds: float = 20.0,
) -> Any:
    """Request JSON with retry/backoff and sanitized errors.

    API tokens must be passed in headers whenever the vendor supports it. This prevents
    secret tokens from appearing in exception URLs and terminal transcripts.
    """
    safe_url = url.split("?")[0]
    safe_params = {k: ("<redacted>" if "token" in k.lower() or "key" in k.lower() else v) for k, v in params.items()}
    for attempt in range(max_retries + 1):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=60)
        except requests.RequestException as exc:
            if attempt >= max_retries:
                raise VendorAPIError(f"Request failed for {safe_url} params={safe_params}: {exc}") from exc
            wait = min(base_backoff_seconds * (2 ** attempt) + random.uniform(0.0, 1.0), 300.0)
            print(f"request error; sleeping {wait:.1f}s before retry {attempt + 1}/{max_retries}")
            time.sleep(wait)
            continue

        if response.status_code == 429:
            if attempt >= max_retries:
                raise VendorRateLimitError(
                    f"HTTP 429 Too Many Requests for {safe_url} params={safe_params}. "
                    "Stop the run, wait for the vendor quota window to reset, then rerun with cache enabled "
                    "and a larger --sleep-seconds value."
                )
            wait = _retry_sleep_seconds(response, attempt, base_backoff_seconds)
            print(f"HTTP 429 rate limit; sleeping {wait:.1f}s before retry {attempt + 1}/{max_retries}")
            time.sleep(wait)
            continue

        try:
            response.raise_for_status()
        except requests.HTTPError as exc:
            raise VendorAPIError(f"HTTP error for {safe_url} params={safe_params}: {exc}") from exc

        payload = response.json()
        if isinstance(payload, dict) and ("Error Message" in payload or "Note" in payload):
            raise VendorAPIError(f"Vendor API returned control message for {safe_url}: {payload}")
        return payload

    raise VendorAPIError(f"Unreachable request loop for {safe_url}")


def fetch_tiingo_prices(
    ticker: str,
    start_date: str,
    end_date: str | None,
    api_key: str,
    *,
    max_retries: int = 5,
    base_backoff_seconds: float = 20.0,
) -> list[dict[str, Any]]:
    """Fetch EOD prices from Tiingo.

    Tiingo supports token authentication in request headers. We use headers instead of
    putting the token in URL parameters so tracebacks cannot reveal API keys.
    """
    params: dict[str, Any] = {"startDate": start_date, "format": "json"}
    if end_date:
        params["endDate"] = end_date
    headers = {"Authorization": f"Token {api_key}"}
    payload = _request_json(
        TIINGO_URL.format(ticker=ticker),
        params=params,
        headers=headers,
        max_retries=max_retries,
        base_backoff_seconds=base_backoff_seconds,
    )
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected Tiingo payload for {ticker}: {type(payload)}")
    return payload


def fetch_alpha_vantage_prices(
    ticker: str,
    api_key: str,
    *,
    max_retries: int = 5,
    base_backoff_seconds: float = 20.0,
) -> dict[str, Any]:
    """Fetch full daily adjusted prices from Alpha Vantage."""
    params = {
        "function": "TIME_SERIES_DAILY_ADJUSTED",
        "symbol": ticker,
        "outputsize": "full",
        "apikey": api_key,
        "datatype": "json",
    }
    payload = _request_json(
        ALPHA_VANTAGE_URL,
        params=params,
        max_retries=max_retries,
        base_backoff_seconds=base_backoff_seconds,
    )
    if not isinstance(payload, dict) or "Time Series (Daily)" not in payload:
        raise RuntimeError(f"Unexpected Alpha Vantage payload for {ticker}: keys={list(payload)[:5] if isinstance(payload, dict) else type(payload)}")
    return payload


def fetch_yfinance_prices(ticker: str, start_date: str, end_date: str | None) -> pd.DataFrame:
    """Fetch public daily prices from yfinance as a fallback route."""
    try:
        import yfinance as yf
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise ModuleNotFoundError("Install yfinance or use Tiingo/Alpha Vantage instead.") from exc
    df = yf.download(ticker, start=start_date, end=end_date, auto_adjust=False, progress=False)
    if df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] for col in df.columns]
    df = df.reset_index()
    return df


def normalize_tiingo_payload(ticker: str, payload: list[dict[str, Any]], source_timestamp: datetime | None = None) -> pd.DataFrame:
    """Normalize Tiingo EOD payload into prices_daily-compatible rows."""
    source_timestamp = source_timestamp or _utc_now_naive()
    rows: list[dict[str, Any]] = []
    for item in payload:
        rows.append(
            {
                "security_id": make_security_id(ticker),
                "trade_date": pd.to_datetime(item.get("date")).date(),
                "open_price": item.get("open"),
                "high_price": item.get("high"),
                "low_price": item.get("low"),
                "close_price": item.get("close"),
                "adj_close": item.get("adjClose", item.get("close")),
                "volume": item.get("volume"),
                "shares_out": None,
                "vendor": "tiingo",
                "source_timestamp": source_timestamp,
            }
        )
    return finalize_price_frame(pd.DataFrame(rows))


def normalize_alpha_vantage_payload(ticker: str, payload: dict[str, Any], source_timestamp: datetime | None = None) -> pd.DataFrame:
    """Normalize Alpha Vantage daily adjusted payload into prices_daily-compatible rows."""
    source_timestamp = source_timestamp or _utc_now_naive()
    series = payload.get("Time Series (Daily)", {})
    rows: list[dict[str, Any]] = []
    for day, values in series.items():
        rows.append(
            {
                "security_id": make_security_id(ticker),
                "trade_date": pd.to_datetime(day).date(),
                "open_price": values.get("1. open"),
                "high_price": values.get("2. high"),
                "low_price": values.get("3. low"),
                "close_price": values.get("4. close"),
                "adj_close": values.get("5. adjusted close", values.get("4. close")),
                "volume": values.get("6. volume"),
                "shares_out": None,
                "vendor": "alpha_vantage",
                "source_timestamp": source_timestamp,
            }
        )
    return finalize_price_frame(pd.DataFrame(rows))


def normalize_yfinance_frame(ticker: str, df: pd.DataFrame, source_timestamp: datetime | None = None) -> pd.DataFrame:
    """Normalize yfinance DataFrame into prices_daily-compatible rows."""
    source_timestamp = source_timestamp or _utc_now_naive()
    if df.empty:
        return pd.DataFrame()
    date_col = "Date" if "Date" in df.columns else "Datetime"
    out = pd.DataFrame(
        {
            "security_id": make_security_id(ticker),
            "trade_date": pd.to_datetime(df[date_col]).dt.date,
            "open_price": df.get("Open"),
            "high_price": df.get("High"),
            "low_price": df.get("Low"),
            "close_price": df.get("Close"),
            "adj_close": df.get("Adj Close", df.get("Close")),
            "volume": df.get("Volume"),
            "shares_out": None,
            "vendor": "yfinance",
            "source_timestamp": source_timestamp,
        }
    )
    return finalize_price_frame(out)


def finalize_price_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce types and compute returns/dollar volume for one or more securities."""
    if df.empty:
        return df
    numeric_cols = ["open_price", "high_price", "low_price", "close_price", "adj_close", "volume", "shares_out"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.date
    df = df.sort_values(["security_id", "trade_date"]).drop_duplicates(["security_id", "trade_date"], keep="last")
    df["ret_raw"] = df.groupby("security_id")["close_price"].pct_change()
    df["ret_adj"] = df.groupby("security_id")["adj_close"].pct_change()
    df["dollar_volume"] = df["adj_close"] * df["volume"]
    ordered = [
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
        "vendor",
        "source_timestamp",
    ]
    return df[ordered]


def _write_raw_payload(raw_dir: Path, ticker: str, payload: Any, suffix: str = "json") -> None:
    path = raw_dir / f"{ticker}.{suffix}"
    if suffix == "json":
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    else:
        raise ValueError(f"Unsupported raw suffix: {suffix}")


def _read_raw_payload(raw_dir: Path, ticker: str) -> Any | None:
    path = raw_dir / f"{ticker}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _payload_date_bounds(payload: Any, vendor: str) -> tuple[date | None, date | None]:
    if vendor == "tiingo" and isinstance(payload, list) and payload:
        dates = [pd.to_datetime(x.get("date")).date() for x in payload if x.get("date")]
    elif vendor == "alpha_vantage" and isinstance(payload, dict):
        dates = [pd.to_datetime(x).date() for x in payload.get("Time Series (Daily)", {}).keys()]
    else:
        dates = []
    if not dates:
        return None, None
    return min(dates), max(dates)


def _cached_payload_covers_request(payload: Any, vendor: str, start_date: str, end_date: str | None) -> bool:
    min_date, max_date = _payload_date_bounds(payload, vendor)
    if min_date is None or max_date is None:
        return False
    requested_start = pd.to_datetime(start_date).date()
    # The requested start can be a weekend/holiday. Accept cache coverage if the first
    # available trading date is within one calendar week of the requested start.
    if (min_date - requested_start).days > 7:
        return False
    if end_date:
        requested_end = pd.to_datetime(end_date).date()
        if max_date < requested_end:
            return False
    return True


def upsert_prices_daily(df: pd.DataFrame, db_path: str | Path) -> int:
    """Insert or replace normalized price rows into DuckDB."""
    if df.empty:
        return 0
    conn = connect(db_path)
    try:
        conn.register("prices_updates", df)
        conn.execute(
            """
            INSERT OR REPLACE INTO prices_daily (
                security_id, trade_date, open_price, high_price, low_price, close_price,
                adj_close, volume, shares_out, ret_raw, ret_adj, dollar_volume,
                vendor, source_timestamp
            )
            SELECT
                security_id, trade_date, open_price, high_price, low_price, close_price,
                adj_close, CAST(volume AS BIGINT), shares_out, ret_raw, ret_adj, dollar_volume,
                vendor, source_timestamp
            FROM prices_updates
            """
        )
    finally:
        conn.close()
    return int(len(df))


def _filter_dates(df: pd.DataFrame, start_date: str, end_date: str | None) -> pd.DataFrame:
    if df.empty:
        return df
    out = df[df["trade_date"] >= pd.to_datetime(start_date).date()].copy()
    if end_date:
        out = out[out["trade_date"] <= pd.to_datetime(end_date).date()].copy()
    return out


def ingest_prices(
    tickers: Iterable[str],
    vendor: str,
    start_date: str,
    end_date: str | None,
    db_path: str | Path,
    api_key: str | None = None,
    sleep_seconds: float = 0.0,
    dry_run: bool = False,
    *,
    use_cache: bool = True,
    continue_on_error: bool = False,
    max_retries: int = 5,
    base_backoff_seconds: float = 20.0,
) -> PriceIngestionResult:
    """Fetch, normalize, and optionally store daily prices.

    Reruns are safe: raw payloads are used as a cache when they cover the requested
    date window. This makes recovery from vendor rate limits much less wasteful.
    """
    vendor = vendor.lower().strip()
    if vendor not in {"tiingo", "alpha_vantage", "yfinance"}:
        raise ValueError("vendor must be one of: tiingo, alpha_vantage, yfinance")
    raw_dir, interim_dir = _ensure_dirs(vendor)
    frames: list[pd.DataFrame] = []
    errors: list[str] = []
    ticker_list = list(dict.fromkeys(t.upper() for t in tickers))

    if vendor == "tiingo" and not api_key:
        raise RuntimeError("TIINGO_API_KEY is required for vendor=tiingo")
    if vendor == "alpha_vantage" and not api_key:
        raise RuntimeError("ALPHA_VANTAGE_API_KEY is required for vendor=alpha_vantage")

    for idx, ticker in enumerate(ticker_list, start=1):
        print(f"[{idx}/{len(ticker_list)}] fetching {ticker} via {vendor}")
        try:
            if vendor in {"tiingo", "alpha_vantage"} and use_cache:
                cached_payload = _read_raw_payload(raw_dir, ticker)
                if _cached_payload_covers_request(cached_payload, vendor, start_date, end_date):
                    print(f"  cache hit: data/raw/prices/{vendor}/{ticker}.json")
                    if vendor == "tiingo":
                        df = normalize_tiingo_payload(ticker, cached_payload)
                    else:
                        df = normalize_alpha_vantage_payload(ticker, cached_payload)
                        df = _filter_dates(df, start_date, end_date)
                    frames.append(df)
                    continue

            if vendor == "tiingo":
                payload = fetch_tiingo_prices(
                    ticker,
                    start_date,
                    end_date,
                    api_key or "",
                    max_retries=max_retries,
                    base_backoff_seconds=base_backoff_seconds,
                )
                _write_raw_payload(raw_dir, ticker, payload)
                df = normalize_tiingo_payload(ticker, payload)
            elif vendor == "alpha_vantage":
                payload = fetch_alpha_vantage_prices(
                    ticker,
                    api_key or "",
                    max_retries=max_retries,
                    base_backoff_seconds=base_backoff_seconds,
                )
                _write_raw_payload(raw_dir, ticker, payload)
                df = normalize_alpha_vantage_payload(ticker, payload)
                df = _filter_dates(df, start_date, end_date)
            else:
                yf_df = fetch_yfinance_prices(ticker, start_date, end_date)
                raw_path = raw_dir / f"{ticker}.csv"
                yf_df.to_csv(raw_path, index=False)
                df = normalize_yfinance_frame(ticker, yf_df)
                df = _filter_dates(df, start_date, end_date)
            frames.append(df)
        except Exception as exc:
            message = f"{ticker}: {type(exc).__name__}: {exc}"
            if continue_on_error:
                print(f"  ERROR skipped: {message}")
                errors.append(message)
            else:
                raise
        finally:
            if sleep_seconds and idx < len(ticker_list):
                time.sleep(sleep_seconds)

    normalized = finalize_price_frame(pd.concat(frames, ignore_index=True)) if frames else pd.DataFrame()
    interim_path = interim_dir / f"prices_daily_{vendor}_{start_date}_{end_date or date.today().isoformat()}.csv"
    normalized.to_csv(interim_path, index=False)
    rows_written = 0
    if not dry_run:
        rows_written = upsert_prices_daily(normalized, db_path)
    return PriceIngestionResult(
        vendor=vendor,
        tickers_requested=len(ticker_list),
        rows_normalized=int(len(normalized)),
        rows_written=rows_written,
        raw_dir=raw_dir,
        interim_path=interim_path,
        errors=tuple(errors),
    )


def _parse_tickers(raw: str | None, config_path: str | Path) -> list[str]:
    if raw:
        return [x.strip().upper() for x in raw.split(",") if x.strip()]
    return load_mvp_tickers(config_path)


def main() -> None:
    load_project_env()
    parser = argparse.ArgumentParser(description="Ingest public-route daily price data.")
    parser.add_argument("--vendor", default=os.getenv("DATA_VENDOR", "tiingo"), choices=["tiingo", "alpha_vantage", "yfinance"])
    parser.add_argument("--tickers", default=None, help="Comma-separated tickers. Defaults to configs/universe.yaml mvp_tickers.")
    parser.add_argument("--config", default=str(DEFAULT_UNIVERSE_CONFIG))
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--end", default=None)
    parser.add_argument("--db", default=os.getenv("RISK_ENGINE_DB_PATH", "data/processed/research.duckdb"))
    parser.add_argument("--schema", default="sql/schema.sql")
    parser.add_argument("--sleep-seconds", type=float, default=0.0)
    parser.add_argument("--dry-run", action="store_true", help="Fetch and normalize but do not write to DuckDB.")
    parser.add_argument("--limit", type=int, default=None, help="Limit tickers for smoke tests.")
    parser.add_argument("--no-cache", action="store_true", help="Ignore existing raw JSON payloads.")
    parser.add_argument("--continue-on-error", action="store_true", help="Skip failed tickers and keep a diagnostic error list.")
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--backoff-seconds", type=float, default=20.0)
    args = parser.parse_args()

    initialize_database(args.db, args.schema)
    sm = build_public_security_master(args.config)
    if not args.dry_run:
        upsert_security_master(sm, args.db)

    tickers = _parse_tickers(args.tickers, args.config)
    if args.limit is not None:
        tickers = tickers[: args.limit]

    api_key = None
    if args.vendor == "tiingo":
        api_key = os.getenv("TIINGO_API_KEY")
    elif args.vendor == "alpha_vantage":
        api_key = os.getenv("ALPHA_VANTAGE_API_KEY")

    result = ingest_prices(
        tickers=tickers,
        vendor=args.vendor,
        start_date=args.start,
        end_date=args.end,
        db_path=args.db,
        api_key=api_key,
        sleep_seconds=args.sleep_seconds,
        dry_run=args.dry_run,
        use_cache=not args.no_cache,
        continue_on_error=args.continue_on_error,
        max_retries=args.max_retries,
        base_backoff_seconds=args.backoff_seconds,
    )
    print("price ingestion summary")
    print(f"  vendor: {result.vendor}")
    print(f"  tickers_requested: {result.tickers_requested}")
    print(f"  rows_normalized: {result.rows_normalized}")
    print(f"  rows_written: {result.rows_written}")
    print(f"  raw_dir: {result.raw_dir}")
    print(f"  interim_path: {result.interim_path}")
    if result.errors:
        print("  errors:")
        for error in result.errors:
            print(f"    - {error}")


if __name__ == "__main__":
    main()
