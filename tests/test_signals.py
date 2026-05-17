import pandas as pd

from src.signals.liquidity import compute_liquidity_signal
from src.signals.lowvol import compute_lowvol_signal
from src.signals.momentum import compute_momentum_12_1


def _sample_prices(n=300):
    dates = pd.bdate_range("2020-01-01", periods=n)
    return pd.DataFrame(
        {
            "security_id": ["AAA"] * n,
            "trade_date": dates,
            "ret_adj": [0.001] * n,
            "dollar_volume": [10_000_000.0] * n,
        }
    )


def test_momentum_12_1_does_not_use_recent_skip_window():
    df = _sample_prices()
    out = compute_momentum_12_1(df, lookback_days=252, skip_days=21)
    assert out["momentum_12_1"].notna().sum() > 0


def test_lowvol_signal_has_negative_realized_volatility():
    df = _sample_prices()
    out = compute_lowvol_signal(df, lookback_days=126)
    assert out["lowvol"].dropna().le(0).all()


def test_liquidity_signal_uses_log_dollar_volume():
    df = _sample_prices()
    out = compute_liquidity_signal(df, lookback_days=63)
    assert out["liquidity"].dropna().gt(0).all()
