import pandas as pd

from src.execution.transaction_costs import linear_cost, spread_cost, square_root_impact_cost


def test_cost_models_return_positive_costs():
    notional = pd.Series([100_000.0, -50_000.0])
    assert linear_cost(notional, cost_bps=5) > 0
    assert spread_cost(notional, half_spread_bps=4) > 0
    impact = square_root_impact_cost(
        shares_traded=pd.Series([1000.0, -500.0]),
        prices=pd.Series([100.0, 50.0]),
        adv_shares=pd.Series([1_000_000.0, 500_000.0]),
        volatility=pd.Series([0.2, 0.3]),
    )
    assert impact > 0
