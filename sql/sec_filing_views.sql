-- Placeholder for SEC EDGAR/companyfacts route.
-- The key rule is that filing_date <= rebalance_date for any fundamental feature.

CREATE VIEW IF NOT EXISTS fundamentals_latest_asof AS
SELECT *
FROM fundamentals_pti;
