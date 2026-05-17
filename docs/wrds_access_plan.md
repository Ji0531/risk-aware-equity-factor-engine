# WRDS / CRSP / Compustat Access Plan

## Goal

Move from public-only platform validation to an institutional data route using:

- CRSP daily/monthly stock files for survivorship-aware prices, delisting returns, distributions, and permanent identifiers.
- Compustat North America fundamentals for filing-period company data.
- CRSP/Compustat Merged (CCM) linking table to connect PERMNO/PERMCO with GVKEY.

## What to request

Ask your university library/business school finance data librarian or WRDS representative for access to:

1. WRDS individual or approved research assistant account.
2. CRSP Stock / Security Files, ideally daily and monthly stock files.
3. Compustat North America fundamentals, annual and quarterly.
4. CRSP/Compustat Merged (CCM) linking table.
5. Permission for WRDS Cloud / SSH access if available, because large CRSP pulls are easier through WRDS Python/SAS/SQL than the web query form.

## Undergraduate path

WRDS access rules depend on your institution. In many cases, undergraduates need one of these:

- a class account created by a standing faculty member;
- library/lab IP-authenticated web access;
- a research assistant account tied to a faculty research project;
- approval by the institution's WRDS representative.

## Email template to librarian / WRDS representative

Subject: Request for WRDS access for academic equity factor research project

Hello,

I am an undergraduate student working on an academic research project titled “Risk-Aware Equity Factor Portfolio Engine: From Alpha Signals to Cost-Aware Portfolio Risk Validation.” The project requires point-in-time equity data controls and will be used for non-commercial academic research and recruiting portfolio documentation.

Could you advise whether I am eligible for WRDS access through the university, and whether our subscription includes the following datasets?

- CRSP U.S. Stock / Security daily and monthly files
- Compustat North America annual and quarterly fundamentals
- CRSP/Compustat Merged (CCM) linking table
- WRDS Cloud or SSH access, if available

If undergraduates require faculty sponsorship, I can provide a faculty supervisor or research assistant context. I will follow all WRDS and vendor terms of use and will not redistribute licensed data.

Thank you,
[Your name]
[University email]
[Department / major]

## Project rule

Until this access is approved, all results are labelled public-only MVP results with survivorship and data-vendor limitations.
