# v1.4.1 README Positioning Hotfix Runbook

## Objective

Fix the final polish static test failure:

```text
AssertionError: assert 'not a market-beating claim' in README.md
```

## Root cause

The README phrase used Markdown emphasis: `**not** a market-beating claim`. The wording was conceptually correct, but the test requires the exact literal substring `not a market-beating claim`.

## Commands

```bash
cd ~/Desktop
unzip -o risk-aware-equity-factor-engine-v1.4.1-readme-positioning-hotfix.zip
cd risk-aware-equity-factor-engine
conda activate risk-factor

find . -type d -name "__pycache__" -prune -exec rm -rf {} +
find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

grep -n "not a market-beating claim" README.md
grep -n "not a live-trading" README.md

pytest -q
bash scripts/v1_4_release_check.sh
bash scripts/v1_4_1_release_check.sh || true
```

If `scripts/v1_4_1_release_check.sh` exists, it should pass. If it does not exist yet, `pytest -q` and `scripts/v1_4_release_check.sh` are sufficient for this hotfix.

## Commit

```bash
git add \
  PATCH_MANIFEST_V1_4_1_README_POSITIONING_HOTFIX.md \
  README.md \
  docs/v1_4_1_readme_positioning_hotfix_runbook.md

git commit -m "v1.4.1 README positioning static-test hotfix"
```

## Safety

Do not commit `.env`, `.pgpass`, `data/raw`, `data/interim`, or `data/processed`.
