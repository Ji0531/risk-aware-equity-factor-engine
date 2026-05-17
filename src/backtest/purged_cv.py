"""Purged and embargoed cross-validation split logic."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta


def purged_cv_splits(
    samples: Sequence[int],
    test_folds: Sequence[Sequence[int]],
    label_start: dict[int, date],
    label_end: dict[int, date],
    embargo_days: int,
) -> list[tuple[list[int], list[int]]]:
    """Create purged/embargoed splits for overlapping financial labels."""
    splits: list[tuple[list[int], list[int]]] = []
    embargo = timedelta(days=embargo_days)
    for test_idx_seq in test_folds:
        test_idx = list(test_idx_seq)
        test_start = min(label_start[i] for i in test_idx)
        test_end = max(label_end[i] for i in test_idx)
        train_idx: list[int] = []
        for i in samples:
            overlaps = not (label_end[i] < test_start or label_start[i] > test_end)
            embargoed = test_end < label_start[i] <= test_end + embargo
            if i not in test_idx and not overlaps and not embargoed:
                train_idx.append(i)
        splits.append((train_idx, test_idx))
    return splits
