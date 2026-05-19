from __future__ import annotations

from pathlib import Path

import pytest

from src.data.wrds_connection import (
    WRDSCredentialError,
    _split_pgpass_line,
    build_pgpass_line,
    escape_pgpass_field,
    inspect_pgpass,
    normalize_wrds_username,
    write_pgpass_entry,
)


def test_normalize_wrds_username_accepts_clean_ascii() -> None:
    assert normalize_wrds_username(" paul03210 ") == "paul03210"
    assert normalize_wrds_username("abc_123-xy.z") == "abc_123-xy.z"


def test_normalize_wrds_username_rejects_non_ascii_ime_prefix() -> None:
    with pytest.raises(WRDSCredentialError):
        normalize_wrds_username("ㅔpaul03210")


def test_split_pgpass_line_handles_escaped_colon() -> None:
    fields = _split_pgpass_line(r"wrds-pgdata.wharton.upenn.edu:9737:wrds:user:pa\:ss")
    assert fields[:4] == ["wrds-pgdata.wharton.upenn.edu", "9737", "wrds", "user"]
    assert fields[4] == "pa:ss"


def test_escape_pgpass_field_escapes_colon_and_backslash() -> None:
    assert escape_pgpass_field(r"pa:ss\word") == r"pa\:ss\\word"


def test_build_pgpass_line_uses_wrds_endpoint_without_printing_password() -> None:
    line = build_pgpass_line("paul03210", r"pa:ss\word")
    assert line.startswith("wrds-pgdata.wharton.upenn.edu:9737:wrds:paul03210:")
    assert r"pa\:ss\\word" in line


def test_inspect_pgpass_missing_file_is_safe(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    status = inspect_pgpass("paul03210")
    assert not status.exists
    assert not status.has_username
    assert "No ~/.pgpass" in status.message


def test_write_pgpass_entry_creates_private_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    path = write_pgpass_entry("paul03210", "secret", overwrite=True)
    assert path.exists()
    assert oct(path.stat().st_mode & 0o777) == "0o600"
    status = inspect_pgpass("paul03210")
    assert status.exists
    assert status.has_username
