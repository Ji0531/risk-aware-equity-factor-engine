from __future__ import annotations

import pandas as pd

from src.backtest.wrds_portfolio_engine import _cap_and_normalize, run_wrds_portfolio_risk


def test_wrds_portfolio_engine_compat_imports() -> None:
    raw = pd.Series([10.0, 1.0, 1.0], index=["a", "b", "c"])
    weights = _cap_and_normalize(raw, max_weight=0.5)

    assert callable(run_wrds_portfolio_risk)
    assert abs(float(weights.sum()) - 1.0) < 1e-12
    assert float(weights.max()) <= 0.5 + 1e-12
