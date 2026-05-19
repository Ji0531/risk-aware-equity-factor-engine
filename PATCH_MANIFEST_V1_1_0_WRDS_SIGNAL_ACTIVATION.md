# PATCH_MANIFEST_V1_1_0_WRDS_SIGNAL_ACTIVATION

Purpose: Activate value and quality signals for the WRDS/CRSP/Compustat/CCM institutional route after the staged WRDS PIT audit passes.

Files added or modified:

- configs/wrds_signals.yaml
- src/signals/wrds_value_quality_pipeline.py
- src/signals/run_wrds_value_quality_signals.py
- tests/test_v1_1_wrds_signal_activation.py
- docs/v1_1_wrds_signal_activation_runbook.md
- scripts/wrds_value_quality_signal_activation.sh

Important discipline:

- Value and quality are activated only for securities with `security_id LIKE 'CRSP:%'` and filing-date-safe `fundamentals_pti` rows.
- Fundamentals are joined as of `filing_date <= signal_date`.
- The module prints only counts and coverage summaries, not licensed WRDS rows.
- Public MVP signals remain unchanged unless this WRDS-specific CLI is run.
