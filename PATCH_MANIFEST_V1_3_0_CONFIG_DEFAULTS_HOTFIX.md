# PATCH_MANIFEST_V1_3_0_CONFIG_DEFAULTS_HOTFIX

Fixes the v1.3.0 WRDS validation/dashboard report failure:

```text
KeyError: 'docs_dir'
```

Root cause: `configs/wrds_validation_dashboard.yaml` omitted `paths.docs_dir` and `paths.dashboard_page`, while `load_config()` required them. The hotfix makes those paths explicit in the YAML config and adds defaults in `load_config()` so older configs do not crash.

Files:

- `configs/wrds_validation_dashboard.yaml`
- `src/reporting/wrds_validation_dashboard.py`
- `tests/test_v1_3_config_defaults_hotfix.py`
- `docs/v1_3_config_defaults_hotfix_runbook.md`
