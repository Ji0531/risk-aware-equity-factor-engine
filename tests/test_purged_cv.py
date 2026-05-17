from datetime import date

from src.backtest.purged_cv import purged_cv_splits


def test_purged_cv_removes_overlapping_and_embargoed_samples():
    samples = [0, 1, 2, 3]
    label_start = {
        0: date(2020, 1, 1),
        1: date(2020, 1, 10),
        2: date(2020, 2, 1),
        3: date(2020, 3, 1),
    }
    label_end = {
        0: date(2020, 1, 20),
        1: date(2020, 1, 30),
        2: date(2020, 2, 20),
        3: date(2020, 3, 20),
    }
    splits = purged_cv_splits(samples, test_folds=[[1]], label_start=label_start, label_end=label_end, embargo_days=10)
    train, test = splits[0]
    assert test == [1]
    assert 0 not in train  # overlaps test label window
    assert 2 not in train  # embargoed after test_end
    assert 3 in train
