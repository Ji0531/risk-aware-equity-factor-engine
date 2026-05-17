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

## Week 5 decisions

- Keep Week 4 baseline results unchanged; do not re-tune signals or weights after seeing cost results.
- Add cost tiers in this order: gross, linear-net, spread-net, impact-net, capacity-adjusted.
- Use liquidity-tier half-spread proxies for public MVP because quoted spreads are unavailable.
- Use shifted rolling ADV and shifted rolling realized volatility for cost estimation to avoid look-ahead leakage.
- Use square-root impact as an implementability proxy, not as broker-grade transaction cost analysis.
- Treat ADV cap breaches and net-performance collapse as diagnostic/failure-case evidence.

## Week 5 cost/capacity decisions

- Public MVP uses liquidity-tier spread proxies because quoted bid/ask spreads are not yet ingested.
- Impact uses a transparent square-root proxy based on rolling ADV dollars and realized volatility.
- Capacity-adjusted tier reports a larger AUM assumption and annual buffer drag rather than claiming the Week 4 baseline is live-tradable.
- Week 5 `executions` persistence uses `week5_*` run IDs so Week 4 baseline execution rows are not overwritten.
- If spread/impact/capacity-adjusted results deteriorate materially, the result will be documented as a failure case rather than tuned away.
