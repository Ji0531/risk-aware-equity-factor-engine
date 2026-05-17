import pandas as pd

from src.risk.var_es import historical_es, historical_var


def test_historical_var_es_are_positive_losses():
    returns = pd.Series([0.01, 0.02, -0.03, -0.05, 0.00, 0.01])
    var = historical_var(returns, level=0.95)
    es = historical_es(returns, level=0.95)
    assert var > 0
    assert es > 0
    assert es >= var
