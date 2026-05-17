# WRDS Access Probe Runbook

Purpose: confirm whether your approved WRDS account can actually query the datasets required for the institutional route.

Account approval is not the same thing as CRSP/Compustat/CCM entitlement. The probe checks metadata and SQL reachability without printing licensed rows.

## Install optional WRDS dependency

```bash
conda activate risk-factor
pip install -r requirements-wrds.txt
```

## Add username only

Do not put your WRDS password in `.env`. Password entry should happen through the WRDS package prompt or your local `.pgpass`.

```text
WRDS_USERNAME=your_wrds_username
```

## Run library-only probe

```bash
python -m src.data.wrds_access_probe --username YOUR_WRDS_USERNAME --list-only
```

## Run SQL entitlement probe

```bash
python -m src.data.wrds_access_probe --username YOUR_WRDS_USERNAME
```

You may send the summary output to the assistant. Do not send password or licensed data rows.

## Expected institutional-route PASS criteria

```text
library checks
  crsp: PASS
  compustat: PASS
  ccm: PASS

SQL probes
  crsp_daily_stock_dsf: PASS
  crsp_monthly_stock_msf: PASS
  compustat_annual_funda: PASS
  compustat_quarterly_fundq: PASS
  ccm_link_history_lnkhist: PASS
```

`ccm_legacy_linktable` can fail if only the modern link-history table is available. Prefer `crsp.ccmxpf_lnkhist` for the project.

## WRDS Cloud / SSH check

The Python probe confirms database query access through the WRDS connection route. SSH/WRDS Cloud is a separate route. Test it manually:

```bash
ssh YOUR_WRDS_USERNAME@wrds-cloud.wharton.upenn.edu
```

If this fails but Python SQL probes pass, we can still proceed with local Python pulls. Cloud/SSH is useful but not required for the MVP.
