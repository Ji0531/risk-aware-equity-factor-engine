from datetime import date, datetime

from src.data.ingest_macro import normalize_fred_observations


def test_normalize_fred_observations_uses_conservative_release_metadata():
    payload = {
        "observations": [
            {"realtime_start": "2024-01-10", "realtime_end": "2024-01-10", "date": "2024-01-01", "value": "5.25"},
            {"realtime_start": "2024-01-10", "realtime_end": "2024-01-10", "date": "2024-01-02", "value": "."},
        ]
    }
    df = normalize_fred_observations("DGS10", payload, conservative_lag_days=7, source_timestamp=datetime(2024, 1, 11))
    assert len(df) == 1
    assert df.loc[0, "series_id"] == "DGS10"
    assert df.loc[0, "observation_date"] == date(2024, 1, 1)
    assert df.loc[0, "release_date"] == date(2024, 1, 10)
    assert df.loc[0, "value"] == 5.25
