import pandas as pd

from src.signals.preprocess import sector_neutralize, winsorize_by_date, zscore_by_date


def test_signal_preprocessing_outputs_expected_shapes():
    df = pd.DataFrame(
        {
            "signal_date": ["2024-01-31"] * 6,
            "sector": ["Tech", "Tech", "Tech", "Health", "Health", "Health"],
            "raw": [1, 2, 100, 3, 4, 5],
        }
    )
    df["win"] = winsorize_by_date(df, "raw")
    df["z"] = zscore_by_date(df, "win")
    neutral = sector_neutralize(df, "z")
    assert len(neutral) == len(df)
    assert abs(neutral.groupby(df["sector"]).mean()).max() < 1e-12
