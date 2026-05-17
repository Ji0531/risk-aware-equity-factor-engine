"""Quality signals are deferred until point-in-time fundamentals are available."""

from __future__ import annotations


def quality_deferred_reason() -> str:
    return "Quality is disabled in the MVP until PIT fundamentals are available."
