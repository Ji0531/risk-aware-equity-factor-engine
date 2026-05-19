# v1.1.0 Institutional Report Update Runbook

This runbook packages the WRDS institutional extension after:

1. Full WRDS institutional data load.
2. Full WRDS value/quality signal activation.
3. Public-vs-WRDS comparison.

The reporting command reads aggregate/derived outputs only. Do not commit or upload `data/processed`, `.env`, or `.pgpass`.

## Command

```bash
python -m src.reporting.run_institutional_report_update \
  --config configs/wrds_release.yaml
```

## Expected outputs

```text
docs/institutional_report_v1_1.md
docs/institutional_report_v1_1.html
docs/model_validation_memo_v1_1_addendum.md
docs/release_notes_v1_1_0.md
docs/v1_1_release_acceptance_summary.csv
```

## Release check

```bash
bash scripts/v1_1_release_check.sh
```

The release check verifies tests, comparison artifacts, PIT audit pass status, no-live-trading language, and no accidental dependence on licensed WRDS rows.
