# Interview Q&A Bank

## 1. What was the core idea?

The project tests whether established equity factor ideas remain credible after implementation constraints: PIT data, transaction costs, capacity, constrained portfolio construction, VaR/ES, stress testing, regime overlay, and validation.

## 2. Did you find a market-beating strategy?

No live-trading claim is made. The correct conclusion is `research_supported_with_limitations`. The validation gate passed overall, but the PBO-style proxy failed, so strategy-selection claims are deliberately downgraded.

## 3. Why is the project differentiated?

The differentiation is not the alpha signal. The differentiation is the infrastructure: PIT audit logs, cost tiers, capacity curves, optimizer diagnostics, risk attribution, conservative regime ablation, validation, and model-risk memo.

## 4. How did you avoid look-ahead bias?

The pipeline uses rebalance-date information sets and PIT audit checks. Price-derived features use only data through the signal date. Fundamentals are deferred until filing-date-anchored data is integrated.

## 5. Why are value and quality missing?

Because public MVP fundamentals were not made point-in-time safe yet. Instead of faking fundamentals, the pipeline explicitly marks value and quality as deferred until WRDS/Compustat/CCM or SEC filing-date data is connected.

## 6. What did costs and capacity show?

Every strategy is reported through gross, linear-net, spread-net, impact-net, and capacity-adjusted tiers. This prevents gross-only overclaiming and reveals implementation risk through turnover, ADV participation, and cost drag.

## 7. What did the optimizer accomplish?

The constrained optimizer is a control layer: it enforces weight, turnover, sector, beta, and ADV constraints while logging solver diagnostics and fallback status. It is not presented as guaranteed performance enhancement.

## 8. What did the regime overlay accomplish?

The rule-based overlay sacrificed annualized return but improved downside metrics such as drawdown and ES. It is positioned as conservative exposure scaling, not factor timing.

## 9. What is the biggest limitation?

The public MVP universe has survivorship limitations. The next institutional step is a WRDS-enhanced route using CRSP, Compustat, and CCM to build a survivorship-aware universe with PIT fundamentals.

## 10. What would you improve next?

Build the WRDS route, add PIT value/quality signals, compare public vs WRDS results, add formal release-date/vintage macro treatment, and extend validation to more universes and rebalance frequencies.
