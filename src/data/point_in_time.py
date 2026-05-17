"""Point-in-time controls and audit helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable


@dataclass(frozen=True)
class FeatureTimestamp:
    """Source timestamp metadata for one feature at one rebalance date."""

    security_id: str
    feature_name: str
    rebalance_date: date
    source_table: str
    source_date: date | None = None
    filing_date: date | None = None
    release_date: date | None = None
    source_timestamp: datetime | None = None

    def latest_available_date(self) -> date | None:
        candidates: list[date] = []
        for item in (self.source_date, self.filing_date, self.release_date):
            if item is not None:
                candidates.append(item)
        if self.source_timestamp is not None:
            candidates.append(self.source_timestamp.date())
        return max(candidates) if candidates else None


def assert_no_future_data(records: Iterable[FeatureTimestamp]) -> None:
    """Raise AssertionError when any feature uses information after rebalance date."""
    failures: list[str] = []
    for rec in records:
        latest = rec.latest_available_date()
        if latest is None:
            failures.append(
                f"{rec.security_id}/{rec.feature_name}: missing source timestamp metadata"
            )
        elif latest > rec.rebalance_date:
            failures.append(
                f"{rec.security_id}/{rec.feature_name}: latest source date {latest} "
                f"> rebalance date {rec.rebalance_date}"
            )
    if failures:
        raise AssertionError("Point-in-time audit failed:\n" + "\n".join(failures))
