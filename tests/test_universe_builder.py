from pathlib import Path

from src.data.universe_builder import build_public_security_master, make_security_id


def test_make_security_id_normalizes_public_ticker():
    assert make_security_id("brk.b") == "US:BRK-B"


def test_build_public_security_master_from_yaml(tmp_path: Path):
    config = tmp_path / "universe.yaml"
    config.write_text(
        """
universe:
  start_date: "2020-01-01"
  mvp_tickers: [AAPL, MSFT, AAPL]
""",
        encoding="utf-8",
    )
    df = build_public_security_master(config)
    assert list(df["ticker"]) == ["AAPL", "MSFT"]
    assert list(df["security_id"]) == ["US:AAPL", "US:MSFT"]
    assert df["source"].iloc[0] == "configs/universe.yaml"
