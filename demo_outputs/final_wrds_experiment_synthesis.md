# Final WRDS Experiment Synthesis

This is the aggregate summary used by the public demo dashboard. Raw WRDS rows are not included.

## Headline

- **Best single factor by full-period Sharpe:** low-volatility.
- **Best composite by full-period Sharpe:** lowvol_value.
- **Best composite by full-period return:** profitability_only.
- **Best quality replacement:** profitability_only.

## What changed after the experiments

The original quality formula was weak. The component audit showed that gross profitability worked well, while the leverage penalty pulled the signal in the wrong direction. Replacing the original quality sleeve with profitability-only improved the quality strategy and gave the strongest return-oriented composite.

## Final decision

For a risk-adjusted composite, use **lowvol_value**. For a higher-return composite with more drawdown, use **profitability_only**. Keep value as the strongest return factor and low-volatility as the most stable single-factor result.
