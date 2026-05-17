from __future__ import annotations

from datetime import date

import pytest

from src.data import ingest_prices as mod


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else []
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._payload


def test_tiingo_request_uses_header_not_token_query(monkeypatch):
    calls = []

    def fake_get(url, params=None, headers=None, timeout=None):
        calls.append((url, params, headers, timeout))
        return FakeResponse(payload=[])

    monkeypatch.setattr(mod.requests, "get", fake_get)
    payload = mod.fetch_tiingo_prices("AAPL", "2020-01-01", None, "SECRET", max_retries=0)
    assert payload == []
    url, params, headers, timeout = calls[0]
    assert "token" not in params
    assert headers == {"Authorization": "Token SECRET"}
    assert "SECRET" not in url
    assert timeout == 60


def test_429_error_message_redacts_sensitive_params(monkeypatch):
    def fake_get(url, params=None, headers=None, timeout=None):
        return FakeResponse(status_code=429)

    monkeypatch.setattr(mod.requests, "get", fake_get)
    with pytest.raises(mod.VendorRateLimitError) as excinfo:
        mod._request_json("https://example.test/path", {"apikey": "SECRET", "symbol": "AAPL"}, max_retries=0)
    message = str(excinfo.value)
    assert "SECRET" not in message
    assert "<redacted>" in message
    assert "AAPL" in message


def test_cached_tiingo_payload_covers_requested_start_date():
    payload = [
        {"date": "2018-01-02T00:00:00.000Z"},
        {"date": "2026-05-15T00:00:00.000Z"},
    ]
    assert mod._cached_payload_covers_request(payload, "tiingo", "2018-01-01", None)
    assert not mod._cached_payload_covers_request(payload, "tiingo", "2010-01-01", None)
    assert mod._payload_date_bounds(payload, "tiingo") == (date(2018, 1, 2), date(2026, 5, 15))
