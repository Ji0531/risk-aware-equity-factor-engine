from __future__ import annotations

import pandas as pd

from src.reporting.wrds_portfolio_report import _wrds_raw_row_language_present, build_acceptance_summary, V12ReportConfig
from pathlib import Path


def test_wrds_raw_row_language_accepts_licensed_rows_wording() -> None:
    text = "Licensed WRDS rows are not printed, committed, or attached to the release."
    assert _wrds_raw_row_language_present(text)


def test_wrds_raw_row_language_accepts_raw_rows_wording() -> None:
    text = "Raw WRDS rows are not included in the repository or release assets."
    assert _wrds_raw_row_language_present(text)


def test_v12_acceptance_raw_wrds_gate_passes_with_report_language() -> None:
    cfg = V12ReportConfig(Path('x'), Path('x'), Path('x'), Path('docs'))
    artifacts = {
        'metrics': pd.DataFrame({'var_95': [0.01], 'es_95': [0.02]}),
        'acceptance': pd.DataFrame({'passed': [True]}),
        'public_comparison': pd.DataFrame({'route': ['wrds']}),
        'portfolio_report_text': 'This is not a live-trading claim. Licensed WRDS rows are not printed, committed, or attached to the release.',
    }
    out = build_acceptance_summary(cfg, artifacts)
    gate = out.loc[out['gate'] == 'no_wrds_raw_rows_in_release', 'passed'].iloc[0]
    assert bool(gate) is True
