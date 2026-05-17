"""Value signals are deferred until point-in-time fundamentals are available."""

from __future__ import annotations


def value_deferred_reason() -> str:
    return "Value is disabled in the MVP until PIT fundamentals are available."
