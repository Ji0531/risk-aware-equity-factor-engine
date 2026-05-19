# Final Interview Script

## 60-second pitch

I built a risk-aware equity factor portfolio engine. The point was not to claim a new alpha, but to test whether known factor ideas survive the same checks an institutional research team would require: point-in-time data, WRDS CRSP/Compustat/CCM lineage, transaction costs, capacity, portfolio constraints, VaR/ES, stress testing, regime overlays, and validation. The final result is a research platform with documented limitations, not a live-trading strategy.

## If asked what failed

The public MVP had weak composite IC and the validation layer kept a PBO-style warning. I kept those limitations in the final reports rather than tuning them away.

## If asked why WRDS matters

WRDS let me move from a public large-cap proxy to a CRSP/Compustat/CCM institutional route with filing-date-safe fundamentals and delisting/corporate-action-aware data handling.
