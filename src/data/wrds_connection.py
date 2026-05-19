"""Safe WRDS connection helpers for the v1.1.0 institutional route.

The functions in this file intentionally avoid printing query result rows.
WRDS/CRSP/Compustat data are licensed. Keep credentials in `.pgpass` or `.env`,
and keep extracted data under ignored `data/raw/wrds` or `data/processed/wrds`.

This module is deliberately defensive because interactive WRDS login prompts can
silently accept a mistyped username. In one observed failure the terminal prompt
showed a Korean IME prefix before the username; the resulting connection attempt
failed with an SSL/OperationalError. The default path now requires a clean ASCII
username and a working `.pgpass` entry before the pipeline queries WRDS.
"""

from __future__ import annotations

from dataclasses import dataclass
import getpass
import os
from pathlib import Path
import re
import stat
import time
from typing import Any, Iterable

import pandas as pd

WRDS_HOST = "wrds-pgdata.wharton.upenn.edu"
WRDS_PORT = 9737
WRDS_DB = "wrds"
WRDS_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


@dataclass(frozen=True)
class WRDSConnectionInfo:
    """Minimal connection metadata safe to print."""

    username: str | None
    connected: bool
    visible_library_count: int | None = None


class WRDSCredentialError(RuntimeError):
    """Raised when WRDS credentials are missing, malformed, or not usable."""


class WRDSConnectionError(RuntimeError):
    """Raised when a WRDS connection cannot be established safely."""


@dataclass(frozen=True)
class PgpassStatus:
    """Credential-file status safe to print."""

    path: str
    exists: bool
    has_username: bool
    permissions_octal: str | None
    message: str


def normalize_wrds_username(username: str | None) -> str | None:
    """Normalize and validate a WRDS username without prompting.

    WRDS usernames are expected to be simple ASCII identifiers. Rejecting
    non-ASCII characters catches accidental IME prefixes such as ``ㅔpaul03210``
    before the WRDS package opens an interactive password prompt.
    """

    if username is None:
        return None
    cleaned = str(username).strip()
    if not cleaned:
        return None
    if not cleaned.isascii() or not WRDS_USERNAME_RE.fullmatch(cleaned):
        raise WRDSCredentialError(
            "Invalid WRDS username. Use only ASCII letters, numbers, '.', '_' or '-'. "
            f"Received {cleaned!r}. If the terminal shows 'Enter your WRDS username [name]:', "
            "press Enter to accept the default; do not retype it with a non-English IME active."
        )
    return cleaned


def get_wrds_username(explicit_username: str | None = None, env_var: str = "WRDS_USERNAME") -> str | None:
    """Return a validated WRDS username without prompting or exposing a password."""

    return normalize_wrds_username(explicit_username or os.environ.get(env_var))


def pgpass_path() -> Path:
    """Return the platform-appropriate pgpass path used by libpq on macOS/Linux."""

    return Path.home() / ".pgpass"


def _split_pgpass_line(line: str) -> list[str]:
    """Split a pgpass line on unescaped colons.

    The password field may contain escaped colons. For our status check we only
    need the first four fields, but this parser avoids false splits.
    """

    fields: list[str] = []
    buf: list[str] = []
    escaped = False
    for ch in line.rstrip("\n"):
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == ":":
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    fields.append("".join(buf))
    return fields



def escape_pgpass_field(value: str) -> str:
    """Escape a field for a libpq .pgpass line.

    libpq uses colon delimiters, so colons and backslashes inside the password
    must be escaped. This lets passwords with ':' or '\\' be stored safely.
    """

    return str(value).replace("\\", "\\\\").replace(":", "\\:")


def build_pgpass_line(username: str, password: str) -> str:
    """Build a WRDS .pgpass line without printing the password."""

    target = normalize_wrds_username(username)
    if target is None:
        raise WRDSCredentialError("WRDS username is required to create ~/.pgpass.")
    if password is None or password == "":
        raise WRDSCredentialError("WRDS password cannot be empty.")
    return f"{WRDS_HOST}:{WRDS_PORT}:{WRDS_DB}:{target}:{escape_pgpass_field(password)}"


def write_pgpass_entry(username: str, password: str, *, overwrite: bool = True) -> Path:
    """Write a WRDS .pgpass entry with safe permissions.

    The password is never printed. Existing ~/.pgpass is overwritten by default
    because stale mistyped usernames are a common source of WRDS connection
    failures during setup. Set overwrite=False to append/update manually later.
    """

    path = pgpass_path()
    line = build_pgpass_line(username, password)
    if overwrite or not path.exists():
        path.write_text(line + "\n", encoding="utf-8")
    else:
        existing = path.read_text(encoding="utf-8", errors="replace").splitlines()
        target = normalize_wrds_username(username)
        filtered = []
        for raw in existing:
            fields = _split_pgpass_line(raw)
            if len(fields) >= 5 and fields[0] == WRDS_HOST and fields[1] == str(WRDS_PORT) and fields[2] == WRDS_DB and fields[3] == target:
                continue
            filtered.append(raw)
        filtered.append(line)
        path.write_text("\n".join(filtered) + "\n", encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    return path


def create_pgpass_interactively(username: str, *, overwrite: bool = True, test_connection: bool = True) -> PgpassStatus:
    """Create ~/.pgpass using the real terminal, not stdin redirection.

    Do not call this from a Python here-document. It uses getpass.getpass(),
    which reads from the controlling terminal when available. The password is
    never echoed and is not returned to the caller.
    """

    target = normalize_wrds_username(username)
    if target is None:
        raise WRDSCredentialError("WRDS username is required to create ~/.pgpass.")
    password = getpass.getpass(f"Enter WRDS password for {target}: ")
    write_pgpass_entry(target, password, overwrite=overwrite)
    status = inspect_pgpass(target)
    if test_connection:
        preflight_pgpass_connection(target)
    return status

def inspect_pgpass(username: str | None = None) -> PgpassStatus:
    """Inspect `.pgpass` without printing credentials."""

    path = pgpass_path()
    if not path.exists():
        return PgpassStatus(
            path=str(path),
            exists=False,
            has_username=False,
            permissions_octal=None,
            message="No ~/.pgpass file found.",
        )

    mode = stat.S_IMODE(path.stat().st_mode)
    permissions = oct(mode)
    target = normalize_wrds_username(username) if username else None
    has_username = False
    try:
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw_line or raw_line.startswith("#"):
                continue
            fields = _split_pgpass_line(raw_line)
            if len(fields) < 5:
                continue
            host, port, dbname, user = fields[:4]
            if host == WRDS_HOST and port == str(WRDS_PORT) and dbname == WRDS_DB:
                if target is None or user == target:
                    has_username = True
                    break
    except OSError as exc:
        return PgpassStatus(
            path=str(path),
            exists=True,
            has_username=False,
            permissions_octal=permissions,
            message=f"Could not read ~/.pgpass: {exc}",
        )

    if mode & (stat.S_IRWXG | stat.S_IRWXO):
        message = "~/.pgpass exists but permissions are too open; run chmod 600 ~/.pgpass."
    elif target and not has_username:
        message = f"~/.pgpass exists but no WRDS entry for username {target!r} was found."
    elif has_username:
        message = "~/.pgpass contains a WRDS entry for the requested username."
    else:
        message = "~/.pgpass exists."
    return PgpassStatus(str(path), True, has_username, permissions, message)


def ensure_pgpass_ready(username: str) -> PgpassStatus:
    """Validate `.pgpass` before opening a non-interactive WRDS connection."""

    target = normalize_wrds_username(username)
    if target is None:
        raise WRDSCredentialError("WRDS username is required. Set WRDS_USERNAME or pass --username.")
    status = inspect_pgpass(target)
    if not status.exists:
        raise WRDSCredentialError(
            "WRDS non-interactive login requires ~/.pgpass. Create it once with the WRDS package, "
            "or run the provided script `bash scripts/wrds_connection_preflight.sh`. "
            "Do not send your password to anyone."
        )
    if status.permissions_octal not in {"0o600", "0o400"}:
        try:
            os.chmod(status.path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError as exc:
            raise WRDSCredentialError(f"Could not chmod 600 ~/.pgpass: {exc}") from exc
        status = inspect_pgpass(target)
    if not status.has_username:
        raise WRDSCredentialError(
            status.message
            + " Remove/recreate the file with the correct username. At the WRDS prompt, if the default is correct, press Enter."
        )
    return status


def preflight_pgpass_connection(username: str, timeout_seconds: int = 20) -> None:
    """Test WRDS Postgres connectivity through libpq/pgpass without prompting.

    This function intentionally runs a tiny metadata query and never prints
    licensed rows. It catches broken `.pgpass`, wrong usernames, VPN/network
    issues, and the observed SSL-close failure before the main WRDS pipeline.
    """

    target = normalize_wrds_username(username)
    if target is None:
        raise WRDSCredentialError("WRDS username is required. Set WRDS_USERNAME or pass --username.")
    ensure_pgpass_ready(target)
    try:
        import psycopg2  # type: ignore
    except ImportError as exc:  # pragma: no cover - optional dependency path
        raise WRDSCredentialError(
            "psycopg2 is required for WRDS preflight. Run `pip install -r requirements-wrds.txt`."
        ) from exc

    try:
        conn = psycopg2.connect(
            host=WRDS_HOST,
            port=WRDS_PORT,
            dbname=WRDS_DB,
            user=target,
            sslmode="require",
            connect_timeout=timeout_seconds,
        )
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        finally:
            conn.close()
    except Exception as exc:
        raise WRDSConnectionError(
            "WRDS preflight failed before querying licensed data. Likely causes: wrong ~/.pgpass entry, "
            "wrong username/password, too-open pgpass permissions, campus/VPN/network issue, or WRDS maintenance. "
            "Fix ~/.pgpass for the exact username, then retry. Do not type a new username at the WRDS prompt; "
            "if the default username is correct, press Enter. "
            f"Underlying error: {exc}"
        ) from exc


def connect_wrds(
    username: str | None = None,
    *,
    allow_prompt: bool = False,
    preflight: bool = True,
    max_retries: int = 2,
    retry_seconds: float = 10.0,
) -> Any:
    """Create a WRDS connection safely.

    By default this function is non-interactive: it validates the username and
    `.pgpass`, then runs a tiny preflight connection. Use ``allow_prompt=True``
    only for a manual setup run.
    """

    target = normalize_wrds_username(username)
    if not target and not allow_prompt:
        raise WRDSCredentialError("WRDS username is required. Set WRDS_USERNAME or pass --username.")

    try:
        import wrds  # type: ignore
    except ImportError as exc:  # pragma: no cover - exercised only without optional dependency
        raise RuntimeError(
            "The optional `wrds` package is not installed. Run `pip install -r requirements-wrds.txt`."
        ) from exc

    if not allow_prompt:
        assert target is not None
        if preflight:
            preflight_pgpass_connection(target)

    last_exc: Exception | None = None
    attempts = max(1, int(max_retries))
    for attempt in range(1, attempts + 1):
        try:
            if target:
                return wrds.Connection(wrds_username=target)
            return wrds.Connection()
        except Exception as exc:  # pragma: no cover - external WRDS path
            last_exc = exc
            if attempt < attempts:
                time.sleep(float(retry_seconds) * attempt)

    raise WRDSConnectionError(
        "Could not establish WRDS connection. This pipeline did not query or print licensed rows. "
        "Check ~/.pgpass, WRDS_USERNAME, VPN/network status, and WRDS maintenance windows. "
        "If you use interactive mode, press Enter at the username prompt when the default is correct. "
        f"Underlying error: {last_exc}"
    ) from last_exc


def list_libraries_safe(conn: Any) -> list[str]:
    """Return accessible WRDS libraries as strings."""

    libs = conn.list_libraries()
    if isinstance(libs, pd.Series):
        return sorted(str(x) for x in libs.dropna().tolist())
    return sorted(str(x) for x in libs)


def require_libraries(conn: Any, required: Iterable[str]) -> dict[str, bool]:
    """Check whether required library prefixes are visible to the account."""

    libs = list_libraries_safe(conn)
    return {prefix: any(lib == prefix or lib.startswith(prefix + "_") for lib in libs) for prefix in required}


def raw_sql_no_print(conn: Any, sql: str) -> pd.DataFrame:
    """Run SQL and return a DataFrame without printing licensed rows."""

    return conn.raw_sql(sql, date_cols=[])


def summarize_result_without_rows(name: str, df: pd.DataFrame) -> str:
    """Create a safe terminal summary for a WRDS result."""

    return f"{name}: rows={len(df)}, columns={len(df.columns)}; licensed rows not printed"
