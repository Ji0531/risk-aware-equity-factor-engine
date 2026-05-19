-- sql/wrds_extract_prices.sql
-- Template only. The runtime query is generated from configs/wrds.yaml.
-- Licensed WRDS data must not be committed.

SELECT
    dsf.permno,
    dsf.date AS trade_date,
    names.ticker,
    names.shrcd,
    names.exchcd,
    ABS(dsf.prc) AS close_price,
    dsf.vol AS volume,
    dsf.shrout AS shares_out,
    dsf.ret,
    dsf.cfacpr,
    dsf.cfacshr,
    dl.dlret
FROM crsp.dsf AS dsf
JOIN crsp.stocknames AS names
  ON dsf.permno = names.permno
 AND dsf.date BETWEEN names.namedt AND COALESCE(names.nameenddt, DATE '9999-12-31')
LEFT JOIN crsp.dsedelist AS dl
  ON dsf.permno = dl.permno
 AND dsf.date = dl.dlstdt
WHERE dsf.date BETWEEN DATE :start_date AND DATE :end_date
  AND names.shrcd IN (10, 11)
  AND names.exchcd IN (1, 2, 3)
ORDER BY dsf.permno, dsf.date;
