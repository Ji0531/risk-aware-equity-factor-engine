# Week 6 Patch Manifest — Constrained Optimizer

This patch adds constrained mean-variance optimization with covariance shrinkage,
turnover control, sector-active controls, beta diagnostics, fallback allocation,
and solver acceptance reporting.

## Files added or modified

```text
configs/optimizer.yaml
src/portfolio/optimizer_mvo.py
src/backtest/optimized_engine.py
src/backtest/run_optimized_backtest.py
tests/test_week6_optimizer.py
docs/week6_optimizer_runbook.md
notebooks/06_optimizer_diagnostics.ipynb
PATCH_MANIFEST_WEEK6.md
DECISIONS.md
TASK_LOG.md
```

## Acceptance gate

Week 6 passes when:

```text
pytest -q passes
optimized_metrics.csv exists
optimizer_diagnostics.csv exists
optimizer_acceptance_summary.csv exists
solver_success_rate >= 0.95 for each optimized strategy, or fallback is documented
portfolio_weights/executions/risk_snapshot contain week6_% rows
weights are fully invested and respect max_weight within numerical tolerance
```

## Research control

Optimized performance should not be marketed as final implementability evidence until
spread/impact/capacity cost tiers are applied to optimized trades. Week 6 is primarily an
optimizer feasibility and diagnostics milestone.


Additional Week 6 control: optimizer diagnostics now include ADV participation rate and breach count where rolling dollar-volume data is available.
