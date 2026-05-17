# Week 8 Runbook — Conservative Regime Overlay

## Purpose

Week 8 adds a rule-based stress-regime overlay. It is not a factor timing or alpha-forecasting module. Its purpose is to test whether conservative exposure scaling, turnover gating, rebalance-threshold widening, and a momentum-crash filter improve downside metrics net of overlay costs.

## Inputs

The pipeline expects prior stages to exist:

```bash
ls -lh data/processed/backtests
ls -lh data/processed/costs_capacity
ls -lh data/processed/optimized
ls -lh data/processed/risk
```

It reads:

- `prices_daily` from DuckDB for equal-weight market-proxy returns.
- `macro_observations_pti` from DuckDB for VIX, credit spread, and term-spread diagnostics when available.
- Week 5 cost-tier returns from `data/processed/costs_capacity`.
- Week 6 optimized returns from `data/processed/optimized`.

## Command

```bash
python -m src.regime.run_regime_overlay \
  --db data/processed/research.duckdb \
  --regime-config configs/regime.yaml \
  --cost-dir data/processed/costs_capacity \
  --optimized-dir data/processed/optimized \
  --output-dir data/processed/regime
```

## Outputs

```text
data/processed/regime/
  regime_state_timeline.csv
  regime_state_summary.csv
  regime_exposure_policy.csv
  regime_input_returns_long.csv
  regime_overlay_daily_returns.csv
  regime_overlay_metrics.csv
  regime_overlay_cumulative_wealth.csv
  regime_overlay_ablation.csv
  regime_acceptance_summary.csv
  momentum_crash_filter_report.csv
  hmm_diagnostic_report.csv
  regime_risk_snapshots.csv
  regime_failure_memo.md
```

## Interpretation

The key file is `regime_acceptance_summary.csv`.

- `downside_improved=True`: overlay improved max drawdown or VaR/ES.
- `turnover_gate_ok=True`: average exposure-scale turnover stayed inside the configured tolerance.
- `sharpe_decay_ok=True`: overlay did not reduce Sharpe beyond the pre-registered tolerance.
- `passed=False`: report the row as a failed overlay or research observation; do not tune thresholds after the fact.

The `regime_failure_memo.md` file is intentionally generated even when the overlay fails. A failed overlay is not a project failure; it is a documented negative result.

## Leakage control

Regime features use lagged market returns and macro release-date as-of joins. No same-day return is used to define the same day's state.

## What not to claim

Do not claim the regime model predicts returns. The module is a conservative risk overlay and must be evaluated by ablation: base strategy versus rule-based overlay, net of overlay costs.
