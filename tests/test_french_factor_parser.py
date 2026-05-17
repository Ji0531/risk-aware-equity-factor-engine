import math

from src.data.ingest_french_factors import parse_french_factor_text


def test_parse_ff5_daily_french_text_percent_to_decimal():
    text = """This file was created by CMPT_ME_BEME_RETS_DAILY
,Mkt-RF,SMB,HML,RMW,CMA,RF
20240102, 0.10, -0.20, 0.30, 0.40, -0.50, 0.01
20240103, -1.00, 2.00, -3.00, 4.00, 5.00, 0.02

Annual Factors:
"""
    df = parse_french_factor_text(text)
    assert df.shape == (2, 7)
    assert str(df.loc[0, "factor_date"]) == "2024-01-02"
    assert math.isclose(df.loc[0, "mkt_rf"], 0.001)
    assert math.isclose(df.loc[1, "rf"], 0.0002)


def test_parse_momentum_daily_french_text():
    text = """Some intro
,Mom
20240102, 0.50
20240103, -0.25

"""
    df = parse_french_factor_text(text)
    assert list(df.columns) == ["factor_date", "mom"]
    assert math.isclose(df.loc[0, "mom"], 0.005)
