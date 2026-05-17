# Risk Register

| Risk | Symptom | Severity | Mitigation | Acceptance evidence |
|---|---|---:|---|---|
| Look-ahead bias | Features available before filing/source date | Critical | PIT assertions and random audit samples | `tests/test_pit_alignment.py`, data audit notebook |
| Survivorship bias | Current winners dominate universe | Critical | Disclose public-only limitation; WRDS extension later | README + final report limitations |
| Overfitting | Many parameter sweeps, one selected Sharpe | Critical | Pre-register questions; robustness matrix | validation configs + failure cases |
| Cost underestimation | Gross Sharpe collapses net of costs | High | Multiple cost tiers and capacity curve | costs/capacity notebook |
| Optimizer instability | Extreme weights or infeasible solver | High | Constraint diagnostics and fallback rank portfolio | optimizer tests and logs |
| Regime instability | States change across windows | Medium/High | Rule-based baseline; HMM only diagnostic | regime ablation memo |
| Weak signal | IC insignificant or unstable | Medium | Report honestly; reduce claims | signal diagnostics notebook |
| Vendor inconsistency | Price/fundamental mismatch | Medium | Data contracts and source audit | data audit notebook |
