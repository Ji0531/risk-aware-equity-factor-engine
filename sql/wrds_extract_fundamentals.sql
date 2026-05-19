-- sql/wrds_extract_fundamentals.sql
-- Template only. The runtime query is generated from configs/wrds.yaml.
-- Use rdq when available; otherwise use conservative filing lags in Python.

SELECT
    gvkey,
    datadate AS fiscal_period_end,
    fyear,
    fyr,
    rdq,
    at AS total_assets,
    lt AS total_liab,
    sale AS revenue,
    gp AS gross_profit,
    oibdp AS operating_income,
    ni AS net_income,
    capx AS capex,
    oancf AS cfo,
    ceq AS common_equity,
    seq AS shareholders_equity,
    txditc AS deferred_taxes,
    pstkrv AS preferred_stock_redemption,
    pstkl AS preferred_stock_liquidating,
    pstk AS preferred_stock
FROM comp.funda
WHERE datadate BETWEEN DATE :start_date AND DATE :end_date
  AND indfmt = 'INDL'
  AND datafmt = 'STD'
  AND consol = 'C'
  AND popsrc = 'D'
ORDER BY gvkey, datadate;
