# Week 5 Patch Manifest — Costs and Capacity

## Objective

Upgrade Week 4 baseline portfolios from simple gross / linear-net reporting to a cost-realism layer with:

- linear transaction cost,
- liquidity-tier spread proxy,
- square-root impact proxy,
- ADV participation diagnostics,
- turnover and cost-drag decomposition,
- AUM capacity curves,
- cost-tier metrics for gross, linear-net, spread-net, impact-net, and capacity-adjusted returns.

## Files changed

```text
configs/execution.yaml
src/execution/transaction_costs.py
src/execution/capacity.py
src/execution/cost_capacity_pipeline.py
src/execution/run_cost_capacity.py
tests/test_week5_cost_capacity.py
docs/week5_costs_capacity_runbook.md
notebooks/05_transaction_costs_capacity.ipynb
PATCH_MANIFEST_WEEK5.md
DECISIONS.md
TASK_LOG.md
```

## Acceptance gate

Week 5 passes only when:

```text
pytest passes
baseline_metrics_cost_tiers.csv exists
all strategies have gross, linear_net, spread_net, impact_net, capacity_adjusted rows
trade_cost_estimates.csv exists and costs are non-negative
adv_usage.csv exists
turnover_decomposition.csv exists
cost_drag_by_source.csv exists
capacity_curve.csv exists
capacity_summary.csv exists
executions contains week5_* rows if persistence is enabled
```

## Non-goals

- This patch does not implement quoted bid/ask spreads.
- This patch does not claim live tradability.
- This patch does not implement optimizer constraints; Week 6 owns constrained MVO/CVaR.
- This patch does not fix public-only survivorship limitations; WRDS route remains the institutional extension.
