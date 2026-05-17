# Decision Log

| Date | Decision | Rationale | Consequence |
|---|---|---|---|
| 2026-05-17 | Use public-only MVP route first | Builds a working project before WRDS dependency | Must disclose survivorship and vendor limitations |
| 2026-05-17 | Use DuckDB for local database | Reproducible, lightweight, SQL-friendly | PostgreSQL remains stretch |
| 2026-05-17 | Defer value and quality until PIT fundamentals are available | Avoid faking unavailable fundamentals | MVP begins with price/volume signals only |
| 2026-05-17 | Treat regime as risk overlay, not alpha | Reduces overfitting risk | Regime module comes after baseline, costs, and risk |
| 2026-05-17 | Build costs/capacity before optimizer | Prevents gross-only backtest story | Every result table must eventually include cost tiers |

## Week 2 data route decision

Decision: Use Tiingo as the primary MVP price vendor, Alpha Vantage as fallback, Kenneth French factors for attribution benchmarks, and FRED for conservative regime diagnostics.

Reason: User confirmed all public API keys are available. WRDS access will be requested but is not yet approved.

Control: Public-only results must disclose survivorship and vendor limitations. FRED data is not treated as vintage-clean until ALFRED/vintage-aware extraction is implemented.

## Week 3 signal engine decision

Decision: Proceed to Week 3 with price/volume signals only: 12-1 momentum, low-volatility, and liquidity penalty/screen. Keep value and quality disabled until WRDS/Compustat/CCM fundamentals are ingested with filing-date or conservative reporting-lag controls.

Reason: WRDS entitlement is now confirmed, but MVP-first execution still requires a stable signal/backtest pipeline before adding more complex institutional data joins.

Control: Do not interpret public-only current-constituent signals as survivorship-free strategy evidence. IC and quintile spread outputs are diagnostics, not tuned alpha claims.

## Week 4 baseline portfolio decision

Decision: Proceed with equal-weight, rank-weight composite, rank-weight momentum, and rank-weight low-volatility long-only baselines before MVO/CVaR.

Reason: Week 3 diagnostics show that the naive composite has negative IC in the current public large-cap universe, while momentum has a positive but modest IC profile. The correct response is not to invert or tune the composite after observing results; it is to run pre-specified baseline portfolios, preserve negative evidence, and document signal behavior.

Control: Week 4 outputs are gross and simple linear-net only. Spread, impact, ADV participation, and capacity become first-class outputs in Week 5. Liquidity remains a screen/cost-awareness input, not standalone alpha.

## Week 5 costs and capacity decision

Decision: Keep Week 4 baseline portfolios unchanged and run Week 5 as a post-backtest implementability layer that computes spread-net, impact-net, and capacity-adjusted results from the stored trade list.

Reason: The correct research discipline is to apply costs to the pre-specified portfolios rather than retuning the signals or weights after observing costs. This isolates whether turnover, spread proxy, square-root impact, and ADV participation make the baseline implementations economically fragile.

Control: Quote-level spreads are unavailable in the public MVP route, so spread is a documented ADV-tier proxy. Square-root impact is a proxy, not observed slippage. Any strategy that collapses after costs remains in the report as a failure case.

## Week 6 constrained optimizer decision

Decision: Add constrained long-only MVO after the baseline and cost/capacity layers are working. Use the signal score only as a small expected-return proxy, not as a calibrated return forecast. Use Ledoit-Wolf covariance shrinkage, hard long-only and max-weight constraints, a one-way turnover cap after initial investment, sector active constraints, soft beta penalty, and a rank-weight fallback path.

Reason: Week 4/5 established reproducible baseline portfolios and implementation-cost diagnostics. Week 6 should test whether a more institutional optimizer can produce feasible portfolios with logged solver status and constraints, not whether optimization can rescue a weak signal.

Control: Optimized results must be reported as optimizer feasibility evidence until spread/impact/capacity tiers are applied to optimized trades. Any solver failure or fallback is logged in `optimizer_diagnostics.csv` and summarized in `optimizer_acceptance_summary.csv`.

## Week 7 decision — risk reporting before regime overlay

Week 6 optimizer passed the feasibility gate, so the next required module is risk and attribution.  Week 7 treats VaR/ES, FF5+MOM factor attribution, sector exposure, concentration, and stress losses as reporting controls rather than alpha-tuning tools.  Regime overlay remains deferred until these risk diagnostics exist for every strategy/cost tier.
