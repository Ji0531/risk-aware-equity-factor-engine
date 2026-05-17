-- Risk-Aware Equity Factor Portfolio Engine
-- DuckDB-compatible minimum research schema.
-- This schema is intentionally explicit about source timestamps for point-in-time audits.

CREATE TABLE IF NOT EXISTS security_master (
    security_id TEXT PRIMARY KEY,
    ticker TEXT NOT NULL,
    permno BIGINT,
    gvkey TEXT,
    cusip8 TEXT,
    exchange TEXT,
    share_class TEXT,
    sic TEXT,
    sector TEXT,
    gics_sector TEXT,
    first_list_date DATE,
    last_list_date DATE,
    is_active BOOLEAN,
    source TEXT,
    source_timestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prices_daily (
    security_id TEXT NOT NULL,
    trade_date DATE NOT NULL,
    open_price DOUBLE,
    high_price DOUBLE,
    low_price DOUBLE,
    close_price DOUBLE,
    adj_close DOUBLE,
    volume BIGINT,
    shares_out DOUBLE,
    ret_raw DOUBLE,
    ret_adj DOUBLE,
    dollar_volume DOUBLE,
    vendor TEXT,
    source_timestamp TIMESTAMP,
    PRIMARY KEY (security_id, trade_date)
);

CREATE TABLE IF NOT EXISTS fundamentals_pti (
    security_id TEXT NOT NULL,
    filing_date DATE NOT NULL,
    fiscal_period_end DATE NOT NULL,
    source_form TEXT,
    book_equity DOUBLE,
    total_assets DOUBLE,
    total_liab DOUBLE,
    revenue DOUBLE,
    gross_profit DOUBLE,
    operating_income DOUBLE,
    net_income DOUBLE,
    capex DOUBLE,
    cfo DOUBLE,
    accruals DOUBLE,
    leverage DOUBLE,
    vendor TEXT,
    source_timestamp TIMESTAMP,
    PRIMARY KEY (security_id, filing_date, fiscal_period_end)
);

CREATE TABLE IF NOT EXISTS factor_benchmarks_daily (
    factor_date DATE PRIMARY KEY,
    mkt_rf DOUBLE,
    smb DOUBLE,
    hml DOUBLE,
    rmw DOUBLE,
    cma DOUBLE,
    mom DOUBLE,
    rf DOUBLE,
    source TEXT,
    source_timestamp TIMESTAMP
);

CREATE TABLE IF NOT EXISTS macro_observations_pti (
    series_id TEXT NOT NULL,
    observation_date DATE NOT NULL,
    release_date DATE NOT NULL,
    value DOUBLE,
    source TEXT,
    source_timestamp TIMESTAMP,
    PRIMARY KEY (series_id, observation_date, release_date)
);

CREATE TABLE IF NOT EXISTS factor_signals_monthly (
    security_id TEXT NOT NULL,
    signal_date DATE NOT NULL,
    value_z DOUBLE,
    momentum_z DOUBLE,
    quality_z DOUBLE,
    lowvol_z DOUBLE,
    liquidity_z DOUBLE,
    composite_score DOUBLE,
    source_max_timestamp TIMESTAMP,
    PRIMARY KEY (security_id, signal_date)
);

CREATE TABLE IF NOT EXISTS portfolio_weights (
    run_id TEXT NOT NULL,
    rebalance_date DATE NOT NULL,
    security_id TEXT NOT NULL,
    pretrade_weight DOUBLE,
    target_weight DOUBLE,
    posttrade_weight DOUBLE,
    PRIMARY KEY (run_id, rebalance_date, security_id)
);

CREATE TABLE IF NOT EXISTS executions (
    run_id TEXT NOT NULL,
    trade_date DATE NOT NULL,
    security_id TEXT NOT NULL,
    shares_traded DOUBLE,
    notional_traded DOUBLE,
    estimated_linear_cost DOUBLE,
    estimated_spread_cost DOUBLE,
    estimated_impact_cost DOUBLE,
    participation_rate DOUBLE,
    PRIMARY KEY (run_id, trade_date, security_id)
);

CREATE TABLE IF NOT EXISTS risk_snapshot (
    run_id TEXT NOT NULL,
    asof_date DATE NOT NULL,
    ex_ante_vol DOUBLE,
    var_95 DOUBLE,
    var_99 DOUBLE,
    es_95 DOUBLE,
    es_99 DOUBLE,
    gross_exposure DOUBLE,
    net_exposure DOUBLE,
    turnover_1m DOUBLE,
    max_drawdown DOUBLE,
    beta DOUBLE,
    tracking_error DOUBLE,
    PRIMARY KEY (run_id, asof_date)
);

CREATE TABLE IF NOT EXISTS pit_audit_log (
    audit_id TEXT NOT NULL,
    run_id TEXT,
    rebalance_date DATE NOT NULL,
    security_id TEXT NOT NULL,
    feature_name TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_date DATE,
    filing_date DATE,
    release_date DATE,
    source_timestamp TIMESTAMP,
    passed BOOLEAN NOT NULL,
    failure_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (audit_id, rebalance_date, security_id, feature_name)
);

CREATE TABLE IF NOT EXISTS experiment_registry (
    run_id TEXT PRIMARY KEY,
    config_hash TEXT,
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    git_commit TEXT,
    data_route TEXT,
    universe_name TEXT,
    notes TEXT
);
