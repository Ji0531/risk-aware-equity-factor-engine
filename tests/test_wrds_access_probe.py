from __future__ import annotations

from src.data.wrds_access_probe import classify_libraries


def test_classify_libraries_detects_core_wrds_entitlements():
    result = classify_libraries(["crsp", "comp", "audit", "crsp_a_ccm"])
    assert result["crsp"].passed
    assert result["compustat"].passed
    assert result["ccm"].passed


def test_classify_libraries_flags_missing_ccm():
    result = classify_libraries(["crsp", "comp"])
    assert result["crsp"].passed
    assert result["compustat"].passed
    assert not result["ccm"].passed
