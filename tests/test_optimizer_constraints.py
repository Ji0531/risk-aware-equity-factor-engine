import pandas as pd

from src.portfolio.constraints import check_long_only_constraints


def test_long_only_constraint_diagnostics_detect_weight_cap_breach():
    weights = pd.Series([0.5, 0.25, 0.25], index=["A", "B", "C"])
    diagnostics = check_long_only_constraints(weights, max_weight=0.3)
    assert diagnostics.fully_invested_error == 0
    assert diagnostics.max_weight_breach > 0
